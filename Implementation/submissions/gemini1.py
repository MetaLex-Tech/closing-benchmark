from collections import defaultdict


def run(x):
    price = x["price"]```python
def run(x: dict) -> dict:
    price: int = x["price"]
    bps: int = x["bps"]
    limit: int = x["limit"]
    minimum: int = x["minimum"]
    cap: int = x["cap"]
    eligible: set[str] = set(x["eligible"])
    events: list = x["events"]

    seen: dict[tuple[str, str, int], tuple[str, list]] = {}
    used_offers: set[str] = set()
    open_offers: dict[str, tuple[str, int]] = {}  # offer -> (holder, cents)
    units: dict[str, int] = {}
    refunds: dict[str, int] = {}
    fees: int = 0
    net: int = 0
    accepted_gross: int = 0
    refused: list[int] = []

    for idx, ev in enumerate(events):
        chain, tx, log, op, args = ev
        ident = (chain, tx, log)
        payload = (op, args)

        if ident in seen:
            if seen[ident] != payload:
                return {"error": "conflict"}
            continue
        seen[ident] = payload

        if op == "revert":
            if args != []:
                refused.append(idx)
            continue

        if op == "fund":
            offer, holder, cents = args
            if offer in used_offers or cents <= 0:
                refused.append(idx)
                continue
            used_offers.add(offer)
            open_offers[offer] = (holder, cents)

        elif op == "reject":
            (offer,) = args
            if offer not in open_offers:
                refused.append(idx)
                continue
            holder, cents = open_offers.pop(offer)
            refunds[holder] = refunds.get(holder, 0) + cents

        elif op == "settle":
            if not args:
                refused.append(idx)
                continue

            batch_offers: set[str] = set()
            valid = True
            batch_gross = 0
            batch_fees = 0
            plan: list[tuple[str, str, int, int, int]] = []  # offer, holder, dep, gross, fee

            for offer, gross in args:
                if offer in batch_offers or offer not in open_offers:
                    valid = False
                    break
                batch_offers.add(offer)
                holder, dep = open_offers[offer]
                if holder not in eligible or gross <= 0 or gross > dep or gross % price != 0:
                    valid = False
                    break
                fee = (gross * bps + 5000) // 10000
                batch_gross += gross
                batch_fees += fee
                plan.append((offer, holder, dep, gross, fee))

            batch_net = batch_gross - batch_fees
            if not valid or batch_net < minimum or accepted_gross + batch_gross > limit:
                refused.append(idx)
                continue

            new_units = dict(units)
            for _, holder, _, gross, _ in plan:
                new_units[holder] = new_units.get(holder, 0) + (gross // price)

            if sum(1 for v in new_units.values() if v > 0) > cap:
                refused.append(idx)
                continue

            for offer, holder, dep, gross, fee in plan:
                del open_offers[offer]
                rem = dep - gross
                if rem > 0:
                    refunds[holder] = refunds.get(holder, 0) + rem

            units = new_units
            fees += batch_fees
            net += batch_net
            accepted_gross += batch_gross

        elif op == "move":
            sender, recipient, qty = args
            if (
                sender == recipient
                or qty <= 0
                or units.get(sender, 0) < qty
                or recipient not in eligible
            ):
                refused.append(idx)
                continue

            new_sender = units[sender] - qty
            new_recipient = units.get(recipient, 0) + qty
            delta_holders = (1 if new_sender > 0 else 0) - (1 if units[sender] > 0 else 0)
            delta_holders += (1 if new_recipient > 0 else 0) - (1 if units.get(recipient, 0) > 0 else 0)
            current_holders = sum(1 for v in units.values() if v > 0)

            if current_holders + delta_holders > cap:
                refused.append(idx)
                continue

            units[sender] = new_sender
            units[recipient] = new_recipient

        else:
            refused.append(idx)

    return {
        "units": {h: u for h, u in units.items() if u > 0},
        "refunds": {h: c for h, c in refunds.items() if c > 0},
        "escrow": {o: c for o, (_, c) in open_offers.items() if c > 0},
        "fees": fees,
        "net": net,
        "refused": refused,
    }
