def run(x):
    seen, offers, units, refunds = {}, {}, {}, {}
    eligible = set(x["eligible"])
    price, bps, limit, minimum, cap = (
        x[k] for k in ("price", "bps", "limit", "minimum", "cap")
    )
    fees = net = accepted = 0
    refused = []

    def add(book, key, amount):
        book[key] = book.get(key, 0) + amount
        if not book[key]:
            del book[key]

    for i, (chain, tx, log, op, args) in enumerate(x["events"]):
        key = (chain, tx, log)
        if key in seen:
            if seen[key] != (op, args):
                return {"error": "conflict"}
            continue
        seen[key] = (op, args)

        if op == "revert":
            continue

        if op == "fund":
            o, h, c = args
            if o not in offers and c > 0:
                offers[o] = (h, c)
                continue

        elif op == "reject":
            o, = args
            if offers.get(o) is not None:
                h, c = offers[o]
                add(refunds, h, c)
                offers[o] = None
                continue

        elif op == "settle":
            batch = args
            pending, issued = {}, units.copy()
            g = f = 0
            for o, a in batch:
                if o in pending or offers.get(o) is None:
                    break
                h, c = offers[o]
                if h not in eligible or not 0 < a <= c or a % price:
                    break
                pending[o] = (h, c - a)
                add(issued, h, a // price)
                g += a
                f += (a * bps + 5000) // 10000
            else:
                if (batch and g - f >= minimum
                        and accepted + g <= limit and len(issued) <= cap):
                    for o, (h, r) in pending.items():
                        add(refunds, h, r)
                        offers[o] = None
                    units = issued
                    accepted += g
                    fees += f
                    net += g - f
                    continue

        elif op == "move":
            s, r, q = args
            if s != r and 0 < q <= units.get(s, 0) and r in eligible:
                count = len(units) - (units[s] == q) + (r not in units)
                if count <= cap:
                    add(units, s, -q)
                    add(units, r, q)
                    continue

        refused.append(i)

    return {
        "units": units,
        "refunds": refunds,
        "escrow": {o: v[1] for o, v in offers.items() if v is not None},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
