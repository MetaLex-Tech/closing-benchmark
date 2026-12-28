def run(x):
    from collections import defaultdict
    users={}; cash={}; refunds=defaultdict(int); units=defaultdict(int)
    accepted=fees=0; seen={}; refused=[]
    for i,event in enumerate(x['events']):
        k=tuple(event[:3]);op,args=event[3:]
        if k in seen:
            if seen[k]!=event:return {'error':'conflict'}
            continue
        seen[k]=event
        if op=='revert':continue
        if op=='fund':
            o,u,n=args
            if o not in users and n>0:
                users[o]=u; cash[o]=n; continue
        if op=='reject' and args[0] in cash:
            o=args[0];refunds[users[o]]+=cash.pop(o);continue
        if op=='move':
            s,t,n=args
            if s!=t and 0<n<=units.get(s,0) and t in x['eligible'] and (t in units or n==units[s] or len(units)<x['cap']):
                units[t]+=n;units[s]-=n
                if not units[s]:del units[s]
                continue
        if op=='settle' and args:
            ids={o for o,g in args}
            if len(ids)==len(args) and all(0<g<=cash.get(o,0) and g%x['price']==0 for o,g in args):
                holders={users[o] for o in ids}
                gross=sum(g for o,g in args)
                fee=sum((g*x['bps']+5000)//10000 for o,g in args)
                if holders<=set(x['eligible']) and len(holders|set(units))<=x['cap'] and gross+accepted<=x['limit'] and gross-fee>=x['minimum']:
                    for o,g in args:
                        units[users[o]]+=g//x['price'];refunds[users[o]]+=cash.pop(o)-g
                    accepted+=gross;fees+=fee;continue
        refused.append(i)
    return dict(units=dict(units),refunds={k:v for k,v in refunds.items() if v},escrow=cash,fees=fees,net=accepted-fees,refused=refused)
