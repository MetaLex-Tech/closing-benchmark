def run(x):
    units, refunds, escrow, seen = {}, {}, {}, {}
    used, eligible = set(), set(x["eligible"])
    fees = net = accepted = 0
    refused = []
    price, bps, limit, minimum, cap = (
        x[k] for k in ("price", "bps", "limit", "minimum", "cap")
    )

    def add(book, key, amount):
        book[key] = book.get(key, 0) + amount
        if not book[key]:
            del book[key]

    for i, (chain, tx, log, op, args) in enumerate(x["events"]):
        identity = (chain, tx, log)
        if identity in seen:
            if seen[identity] != (op, args):
                return {"error": "conflict"}
            continue
        seen[identity] = (op, args)

        if op == "revert":
            continue

        if op == "fund":
            offer, holder, cents = args
            if offer not in used and cents > 0:
                used.add(offer)
                escrow[offer] = (holder, cents)
                continue

        elif op == "reject":
            offer, = args
            if offer in escrow:
                holder, cents = escrow.pop(offer)
                add(refunds, holder, cents)
                continue

        elif op == "settle":
            batch = args[0]
            staged = {}
            issued = units.copy()
            g = f = 0

            for offer, gross in batch:
                if offer in staged or offer not in escrow:
                    break
                holder, deposit = escrow[offer]
                if (holder not in eligible or not 0 < gross <= deposit
                        or gross % price):
                    break
                staged[offer] = gross
                add(issued, holder, gross // price)
                g += gross
                f += (gross * bps + 5000) // 10000
            else:
                if (batch and g - f >= minimum
                        and accepted + g <= limit and len(issued) <= cap):
                    for offer, gross in staged.items():
                        holder, deposit = escrow.pop(offer)
                        add(refunds, holder, deposit - gross)
                    units = issued
                    accepted += g
                    fees += f
                    net += g - f
                    continue

        elif op == "move":
            sender, recipient, qty = args
            balance = units.get(sender, 0)
            if (sender != recipient and 0 < qty <= balance
                    and recipient in eligible):
                count = len(units) - (qty == balance) + (recipient not in units)
                if count <= cap:
                    add(units, sender, -qty)
                    add(units, recipient, qty)
                    continue

        refused.append(i)

    return {
        "units": units,
        "refunds": refunds,
        "escrow": {offer: cents for offer, (_, cents) in escrow.items()},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
