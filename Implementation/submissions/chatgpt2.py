def run(x):
    seen = {}
    used = set()
    eligible = set(x["eligible"])
    units, refunds, escrow = {}, {}, {}
    fees = net = accepted = 0
    refused = []
    price, bps = x["price"], x["bps"]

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
            o, h, c = args
            if o not in used and c > 0:
                used.add(o)
                escrow[o] = (h, c)
                continue

        elif op == "reject":
            o, = args
            if o in escrow:
                h, c = escrow.pop(o)
                add(refunds, h, c)
                continue

        elif op == "settle":
            batch = args
            pending = units.copy()
            gross = charge = 0
            offers = set()
            if batch:
                for o, g in batch:
                    if o in offers or o not in escrow:
                        break
                    h, c = escrow[o]
                    if h not in eligible or not 0 < g <= c or g % price:
                        break
                    offers.add(o)
                    gross += g
                    charge += (g * bps + 5000) // 10000
                    add(pending, h, g // price)
                else:
                    if (gross - charge >= x["minimum"]
                            and accepted + gross <= x["limit"]
                            and len(pending) <= x["cap"]):
                        units = pending
                        accepted += gross
                        fees += charge
                        net += gross - charge
                        for o, g in batch:
                            h, c = escrow.pop(o)
                            add(refunds, h, c - g)
                        continue

        elif op == "move":
            s, r, q = args
            if s != r and r in eligible and 0 < q <= units.get(s, 0):
                count = len(units) + (r not in units) - (units[s] == q)
                if count <= x["cap"]:
                    add(units, s, -q)
                    add(units, r, q)
                    continue

        refused.append(i)

    return {
        "units": units,
        "refunds": refunds,
        "escrow": {o: c for o, (h, c) in escrow.items()},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
