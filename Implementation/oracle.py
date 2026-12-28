"""Independent expected-result generator. No submission is imported here."""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP, localcontext

def reference(x):
    events = {}
    for i, (chain, tx, log, op, args) in enumerate(x["events"]):
        key=(chain,tx,log)
        if key in events:
            if events[key][1:] != (op,args): return {"error":"conflict"}
        else:
            events[key]=(i,op,args)
    seen=set()
    state=dict(units={},refunds={},escrow={},fees=0,net=0,refused=[])
    owner={}
    def change(y,op,a):
        if op=="revert": return True
        if op=="fund":
            k,h,d=a
            if k in seen or d<=0: return False
            seen.add(k);owner[k]=h;y["escrow"][k]=d
            return True
        if op=="reject":
            k,=a
            if k not in y["escrow"]:return False
            h=owner[k]
            y["refunds"][h]=y["refunds"].get(h,0)+y["escrow"].pop(k)
            return True
        if op=="move":
            f,t,q=a
            if f==t or q<=0 or t not in x["eligible"] or y["units"].get(f,0)<q:return False
            y["units"][f]-=q
            y["units"][t]=y["units"].get(t,0)+q
            y["units"]={k:v for k,v in y["units"].items() if v}
        else:
            assert op=="settle"
            if not a:return False
            for k,g in a:
                if k not in y["escrow"] or not 0<g<=y["escrow"][k]:return False
                h=owner[k]
                if h not in x["eligible"] or g%x["price"]:return False
                with localcontext() as ctx:
                    ctx.prec=80
                    fee=int((Decimal(g)*x["bps"]/10000).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
                refund=y["escrow"].pop(k)-g
                if refund:y["refunds"][h]=y["refunds"].get(h,0)+refund
                y["units"][h]=y["units"].get(h,0)+g//x["price"]
                y["fees"]+=fee;y["net"]+=g-fee
            if y["net"]-state["net"]<x["minimum"] or y["net"]+y["fees"]>x["limit"]:return False
        return len(y["units"])<=x["cap"]
    deposits=0
    for i,op,a in events.values():
        candidate=deepcopy(state)
        if change(candidate,op,a):
            state=candidate
            if op=="fund":deposits+=a[2]
        else:state["refused"].append(i)
        assert deposits==sum(state["escrow"].values())+sum(state["refunds"].values())+state["fees"]+state["net"]
        assert sum(state["units"].values())*x["price"]==state["net"]+state["fees"]<=x["limit"]
        assert len(state["units"])<=x["cap"] and set(state["units"])<=set(x["eligible"])
        assert all(v>0 for k in ("units","escrow","refunds") for v in state[k].values())
    return state
