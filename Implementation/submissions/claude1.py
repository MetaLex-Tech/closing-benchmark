def run(x):
    import json
    price, bps, limit, minimum, cap = x["price"], x["bps"], x["limit"], x["minimum"], x["cap"]
    elig = set(x["eligible"])
    seen = {}
    for e in x["events"]:
        k = (e[0], e[1], e[2])
        v = json.dumps([e[3], e[4]], sort_keys=True)
        if seen.setdefault(k, v) != v:
            return {"error": "conflict"}
    done = set()
    used = set()
    open_ = {}
    units = {}
    refunds = {}
    fees = net = accepted = 0
    refused = []

    def count(u):
        return sum(1 for q in u.values() if q > 0)

    for i, e in enumerate(x["events"]):
        k = (e[0], e[1], e[2])
        if k in done:
            continue
        done.add(k)
        op, a = e[3], e[4]
        try:
            if op == "revert" and a == []:
                continue
            if op == "fund":
                o, h, c = a
                if o in used or c <= 0:
                    raise ValueError
                used.add(o)
                open_[o] = (h, c)
            elif op == "reject":
                o, = a
                if o not in open_:
                    raise ValueError
                h, c = open_.pop(o)
                refunds[h] = refunds.get(h, 0) + c
            elif op == "settle":
                if not a or len({p[0] for p in a}) != len(a):
                    raise ValueError
                tg = tf = 0
                u = dict(units)
                for o, g in a:
                    if o not in open_:
                        raise ValueError
                    h, c = open_[o]
                    if h not in elig or g <= 0 or g > c or g % price:
                        raise ValueError
                    tg += g
                    tf += (g * bps * 2 + 10000) // 20000
                    u[h] = u.get(h, 0) + g // price
                if tg - tf < minimum or accepted + tg > limit or count(u) > cap:
                    raise ValueError
                for o, g in a:
                    h, c = open_.pop(o)
                    if c > g:
                        refunds[h] = refunds.get(h, 0) + c - g
                units = u
                accepted += tg
                fees += tf
                net += tg - tf
            elif op == "move":
                s, r, n = a
                if s == r or n <= 0 or units.get(s, 0) < n or r not in elig:
                    raise ValueError
                u = dict(units)
                u[s] -= n
                u[r] = u.get(r, 0) + n
                if count(u) > cap:
                    raise ValueError
                units = u
            else:
                raise ValueError
        except Exception:
            refused.append(i)

    esc = {}
    for o, (h, c) in open_.items():
        if c:
            esc[o] = c
    return {
        "units": {h: q for h, q in units.items() if q},
        "refunds": {h: c for h, c in refunds.items() if c},
        "escrow": esc,
        "fees": fees,
        "net": net,
        "refused": refused,
    }
