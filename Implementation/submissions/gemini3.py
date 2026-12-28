from collections import defaultdict


def run(x):
    price = x["price"]
    bps = x["bps"]
    limit = x["limit"]
    minimum = x["minimum"]
    cap = x["cap"]
    eligible = set(x["eligible"])

    seen = {}
    used_offers = set()
    open_offers = {}  # offer -> [holder, deposit]
    units = defaultdict(int)
    refunds = defaultdict(int)
    fees = 0
    net = 0
    accepted_gross = 0
    refused = []

    for idx, ev in enumerate(x["events"]):
        chain, tx, log, op, args = ev
        key = (chain, tx, log)
        payload = (op, args)

        if key in seen:
            if seen[key] != payload:
                return {"error": "conflict"}
            continue
        seen[key] = payload

        if op == "revert" and args == []:
            continue

        if op == "fund":
            offer, holder, cents = args
            if offer in used_offers or cents <= 0:
                refused.append(idx)
                continue
            used_offers.add(offer)
            open_offers[offer] = [holder, cents]

        elif op == "reject":
            (offer,) = args
            if offer not in open_offers:
                refused.append(idx)
                continue
            holder, deposit = open_offers.pop(offer)
            refunds[holder] += deposit

        elif op == "settle":
            if not args:
                refused.append(idx)
                continue

            batch_offers = set()
            valid = True
            batch_gross = 0
            batch_fees = 0
            batch_net = 0
            unit_deltas = defaultdict(int)
            refund_deltas = defaultdict(int)

            for offer, gross in args:
                if offer in batch_offers or offer not in open_offers:
                    valid = False
                    break
                batch_offers.add(offer)
                holder, deposit = open_offers[offer]
                if (
                    holder not in eligible
                    or gross <= 0
                    or gross > deposit
                    or gross % price != 0
                ):
                    valid = False
                    break

                fee = (gross * bps + 5000) // 10000
                item_net = gross - fee
                batch_gross += gross
                batch_fees += fee
                batch_net += item_net
                unit_deltas[holder] += gross // price
                refund_deltas[holder] += deposit - gross

            if (
                not valid
                or batch_net < minimum
                or accepted_gross + batch_gross > limit
            ):
                refused.append(idx)
                continue

            pos_holders = sum(1 for u in units.values() if u > 0)
            for h, du in unit_deltas.items():
                if units[h] == 0 and du > 0:
                    pos_holders += 1

            if pos_holders > cap:
                refused.append(idx)
                continue

            for offer in batch_offers:
                del open_offers[offer]
            for h, du in unit_deltas.items():
                units[h] += du
            for h, dr in refund_deltas.items():
                if dr:
                    refunds[h] += dr
            accepted_gross += batch_gross
            fees += batch_fees
            net += batch_net

        elif op == "move":
            sender, recipient, qty = args
            if (
                sender == recipient
                or qty <= 0
                or units[sender] < qty
                or recipient not in eligible
            ):
                refused.append(idx)
                continue

            pos_holders = sum(1 for u in units.values() if u > 0)
            if units[sender] == qty:
                pos_holders -= 1
            if units[recipient] == 0:
                pos_holders += 1

            if pos_holders > cap:
                refused.append(idx)
                continue

            units[sender] -= qty
            units[recipient] += qty

        else:
            refused.append(idx)

    return {
        "units": {h: u for h, u in units.items() if u > 0},
        "refunds": {h: r for h, r in refunds.items() if r > 0},
        "escrow": {o: d for o, (_, d) in open_offers.items() if d > 0},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
