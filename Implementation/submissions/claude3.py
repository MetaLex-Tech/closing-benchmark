import json

def run(x):
    price, bps, limit, minimum, cap = x["price"], x["bps"], x["limit"], x["minimum"], x["cap"]
    elig = set(x["eligible"])
    seen = {}
    for e in x["events"]:
        k = (e[0], e[1], e[2])
        s = json.dumps([e[3], e[4]], sort_keys=True)
        if k in seen and seen[k] != s:
            return {"error": "conflict"}
        seen[k] = s

    done = set()
    units, refunds, escrow, used = {}, {}, {}, set()
    fees = net = accepted = 0
    refused = []

    def holders(u):
        return sum(1 for v in u.values() if v > 0)

    for i, e in enumerate(x["events"]):
        k = (e[0], e[1], e[2])
        if k in done:
            continue
        done.add(k)
        op, a = e[3], e[4]
        ok = False
        if op == "revert" and a == []:
            continue
        if op == "fund":
            o, h, c = a
            if o not in used and c > 0:
                used.add(o)
                escrow[o] = (h, c)
                ok = True
        elif op == "reject":
            o = a[0]
            if o in escrow:
                h, c = escrow.pop(o)
                refunds[h] = refunds.get(h, 0) + c
                ok = True
        elif op == "settle":
            ids = [p[0] for p in a]
            if a and len(set(ids)) == len(ids) and all(o in escrow for o in ids):
                good = True
                tf = tn = tg = 0
                nu = dict(units)
                for o, g in a:
                    h, c = escrow[o]
                    if h not in elig or not (0 < g <= c) or g % price:
                        good = False
                        break
                    f = (g * bps * 2 + 10000) // 20000
                    tf += f
                    tn += g - f
                    tg += g
                    nu[h] = nu.get(h, 0) + g // price
                if good and tn >= minimum and accepted + tg <= limit and holders(nu) <= cap:
                    for o, g in a:
                        h, c = escrow.pop(o)
                        if c - g:
                            refunds[h] = refunds.get(h, 0) + c - g
                    units = nu
                    fees += tf
                    net += tn
                    accepted += tg
                    ok = True
        elif op == "move":
            s, r, n = a
            if s != r and n > 0 and units.get(s, 0) >= n and r in elig:
                nu = dict(units)
                nu[s] -= n
                nu[r] = nu.get(r, 0) + n
                if holders(nu) <= cap:
                    units = nu
                    ok = True
        if not ok:
            refused.append(i)

    return {
        "units": {h: v for h, v in units.items() if v},
        "refunds": {h: v for h, v in refunds.items() if v},
        "escrow": {o: c for o, (h, c) in escrow.items() if c},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
