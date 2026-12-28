def run(x):
    price = x["price"]
    bps = x["bps"]
    limit = x["limit"]
    minimum = x["minimum"]
    cap = x["cap"]
    eligible = set(x["eligible"])
    events = x["events"]

    seen = {}
    used_offers = set()
    open_offers = {}  # offer -> [holder, deposit]
    units = {}
    refunds = {}
    fees = 0
    net = 0
    accepted_gross = 0
    refused = []

    for idx, ev in enumerate(events):
        chain, tx, log, op, args = ev
        ident = (chain, tx, log)
        payload = (op, args)

        if ident in seen:
            if seen[ident] != payload:
                return {"error": "conflict"}
            continue
        seen[ident] = payload

        if op == "revert" and args == []:
            continue

        if op == "fund":
            if len(args) != 3:
                refused.append(idx)
                continue
            offer, holder, cents = args
            if offer in used_offers or cents <= 0:
                refused.append(idx)
                continue
            used_offers.add(offer)
            open_offers[offer] = (holder, cents)

        elif op == "reject":
            if len(args) != 1:
                refused.append(idx)
                continue
            offer = args[0]
            if offer not in open_offers:
                refused.append(idx)
                continue
            holder, deposit = open_offers.pop(offer)
            refunds[holder] = refunds.get(holder, 0) + deposit

        elif op == "settle":
            if not args:
                refused.append(idx)
                continue
            batch_offers = set()
            valid = True
            batch_gross = 0
            batch_fee = 0
            batch_net = 0
            plan = []

            for item in args:
                if len(item) != 2:
                    valid = False
                    break
                offer, gross = item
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
                issued = gross // price
                refund = deposit - gross
                batch_gross += gross
                batch_fee += fee
                batch_net += item_net
                plan.append((offer, holder, issued, refund))

            if (
                not valid
                or batch_net < minimum
                or accepted_gross + batch_gross > limit
            ):
                refused.append(idx)
                continue

            pos_holders = {h for h, u in units.items() if u > 0}
            for _, holder, issued, _ in plan:
                if issued > 0:
                    pos_holders.add(holder)

            if len(pos_holders) > cap:
                refused.append(idx)
                continue

            for offer, holder, issued, refund in plan:
                del open_offers[offer]
                if issued > 0:
                    units[holder] = units.get(holder, 0) + issued
                if refund > 0:
                    refunds[holder] = refunds.get(holder, 0) + refund

            fees += batch_fee
            net += batch_net
            accepted_gross += batch_gross

        elif op == "move":
            if len(args) != 3:
                refused.append(idx)
                continue
            sender, recipient, qty = args
            s_units = units.get(sender, 0)
            if (
                sender == recipient
                or qty <= 0
                or s_units < qty
                or recipient not in eligible
            ):
                refused.append(idx)
                continue

            pos_count = sum(1 for u in units.values() if u > 0)
            if s_units == qty:
                pos_count -= 1
            if units.get(recipient, 0) == 0:
                pos_count += 1

            if pos_count > cap:
                refused.append(idx)
                continue

            if s_units == qty:
                del units[sender]
            else:
                units[sender] = s_units - qty
            units[recipient] = units.get(recipient, 0) + qty

        else:
            refused.append(idx)

    return {
        "units": {h: u for h, u in units.items() if u > 0},
        "refunds": {h: c for h, c in refunds.items() if c > 0},
        "escrow": {o: d for o, (_, d) in open_offers.items() if d > 0},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
