import json

def run(x):
    ev = x["events"]
    seen = {}
    for e in ev:
        k = (e[0], e[1], e[2])
        v = json.dumps([e[3], e[4]], sort_keys=True)
        if k in seen and seen[k] != v:
            return {"error": "conflict"}
        seen[k] = v
    price, bps, limit, minimum, cap = x["price"], x["bps"], x["limit"], x["minimum"], x["cap"]
    elig = set(x["eligible"])
    units, refunds, esc = {}, {}, {}
    used = set()
    fees = net = acc = 0
    refused = []
    done = set()

    def holders(u):
        return sum(1 for v in u.values() if v > 0)

    for i, e in enumerate(ev):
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
                if o in used or not isinstance(c, int) or c <= 0:
                    raise ValueError
                used.add(o)
                esc[o] = (h, c)
            elif op == "reject":
                (o,) = a
                if o not in esc:
                    raise ValueError
                h, c = esc.pop(o)
                refunds[h] = refunds.get(h, 0) + c
            elif op == "settle":
                if not a:
                    raise ValueError
                ids = [p[0] for p in a]
                if len(set(ids)) != len(ids):
                    raise ValueError
                tf = tg = 0
                u = dict(units)
                for o, g in a:
                    if o not in esc:
                        raise ValueError
                    h, c = esc[o]
                    if h not in elig or g <= 0 or g > c or g % price:
                        raise ValueError
                    f = (g * bps * 2 + 10000) // 20000
                    tf += f
                    tg += g
                    u[h] = u.get(h, 0) + g // price
                if tg - tf < minimum or acc + tg > limit or holders(u) > cap:
                    raise ValueError
                for o, g in a:
                    h, c = esc.pop(o)
                    if c > g:
                        refunds[h] = refunds.get(h, 0) + c - g
                units = u
                fees += tf
                net += tg - tf
                acc += tg
            elif op == "move":
                s, r, n = a
                if s == r or n <= 0 or units.get(s, 0) < n or r not in elig:
                    raise ValueError
                u = dict(units)
                u[s] -= n
                u[r] = u.get(r, 0) + n
                if holders(u) > cap:
                    raise ValueError
                units = u
            else:
                raise ValueError
        except Exception:
            refused.append(i)
    em = {}
    for o, (h, c) in esc.items():
        if c:
            em[o] = c
    return {
        "units": {h: v for h, v in units.items() if v},
        "refunds": {h: v for h, v in refunds.items() if v},
        "escrow": em,
        "fees": fees,
        "net": net,
        "refused": refused,
    }
