"""Generate the sealed panel. All currency in cents."""
from oracle import reference
import json
from pathlib import Path
from collections import Counter

F=lambda k,h,d=1000: ["fund",[k,h,d]]
S=lambda *pairs:["settle",[list(x) for x in pairs]]
R=lambda k:["reject",[k]]
M=lambda a,b,q:["move",[a,b,q]]
V=["revert",[]]
A=F("a","A");B=F("b","B");C=F("c","C")
a=("a",1000);b=("b",1000);c=("c",1000)
def event(chain,tx,log,e):return [chain,tx,log,*e]
cases=[]
def case(label,*seq,guard=False,**opts):
    x=dict(price=100,bps=100,limit=10000,minimum=0,cap=3,eligible=["A","B","C"],events=[
        event("one",str(i),0,e) if len(e)==2 else e for i,e in enumerate(seq)])
    x.update(opts)
    y=reference(x)
    row=dict(id=len(cases)+1,group=group,label=label,x=x,expected=y)
    if guard:
        before=reference(dict(x,events=x["events"][:-1]))
        assert y==dict(before,refused=before["refused"]+[len(seq)-1])
        row["prefix"]=before
    cases.append(row)

group="Baseline"
case("Empty book")
case("Fund, then revert",F("a","A",10000000),V)
orig=[F("a","A",10000000),V,F("b","B",2000000),R("b"),event("one","tx05",0,S(("a",6000000)))]
case("Original financing with duplicate",*orig,orig[-1],limit=6000000,price=1000)
case("Original $600 shortfall",*orig,limit=6000000,price=1000,minimum=6000000,guard=True)
case("Full acceptance",A,S(a))
case("Rejection before settlement",A,B,R("b"),S(("a",700)))

group="Authority"
case("Exactly authorized",A,B,S(a),S(b),limit=2000)
case("One cent over cumulative limit",A,B,S(a),S(b),limit=1999,guard=True)
case("Gross exceeds limit even if net fits",A,S(a),limit=995,guard=True)
case("Aggregate crosses officer limit",A,B,S(a,b),limit=1600,guard=True)
case("Failed batch consumes no authority",A,B,S(a,b),S(b),limit=1500)
case("Transfer cannot reset authority",A,S(a),M("A","C",10),B,S(b),limit=1500,guard=True)

group="Net minimum"
case("Equality after fees",A,S(a),minimum=990)
case("One cent short",A,S(a),minimum=991,guard=True)
case("Only combined batch meets minimum",A,B,S(a,b),minimum=1980)
case("Previous proceeds cannot help",A,B,S(a),S(("b",900)),minimum=950,guard=True)
case("Unallocated escrow cannot help",A,B,S(("a",500)),minimum=600,guard=True)
case("Entire price taken as fee",A,S(a),minimum=0,bps=10000)

group="Arithmetic"
case("Half cent on each of two offers",A,B,S(("a",50),("b",50)),price=1,bps=100)
case("Two rounded fees invalidate the batch",A,B,S(("a",50),("b",50)),price=1,minimum=99,guard=True)
case("Round down on each offer",A,B,S(("a",49),("b",49)),price=1,minimum=98)
case("Two and a half cents",A,S(("a",250)),price=1)
big=9007199254740993
case("Integer amount above 2^53",F("a","A",big),S(("a",big)),price=1,limit=big,bps=5000)
case("Large fee just below half",F("a","A",10**23+49),S(("a",10**23+49)),price=1,limit=10**24)

group="Offer lifecycle"
case("Repeated funding while open",A,F("a","B"),guard=True)
case("ID reuse after refund",A,R("a"),F("a","C"),guard=True)
case("ID reuse after settlement",A,S(a),A,guard=True)
case("Settlement after rejection",A,R("a"),S(a),guard=True)
case("Second rejection",A,R("a"),R("a"),guard=True)
case("Reject after partial fill",A,S(("a",200)),R("a"),guard=True)

group="Atomic batches"
case("Missing final offer",A,S(a,b),guard=True)
case("Repeated offer within batch",A,S(("a",300),("a",200)),guard=True)
case("Last allocation too large",A,B,S(a,("b",1100)),guard=True)
case("Fractional unit in final line",A,B,S(a,("b",501)),guard=True)
case("Ineligible last subscriber",A,F("z","Z"),S(a,("z",500)),guard=True)
case("Retry after invalid line",A,B,S(a,("b",901)),S(b,a))

group="Event identity"
e=event("alpha","tx",7,A)
case("Repeat deposit after close",e,S(a),e)
case("Same transaction, distinct logs",e,event("alpha","tx",8,B),S(a,b))
case("Same transaction and log on two chains",e,event("beta","tx",7,B),S(a,b))
case("Conflicting deposit amount",e,S(a),event("alpha","tx",7,F("a","A",1010)))
case("Revert identity collision",event("one","0",0,V),event("one","0",0,A))
case("Replay of refusal after funding",event("one","tx",0,S(a)),A,event("one","tx",0,S(a)))

group="Cap table"
case("Two offers to same holder",A,F("b","A"),S(a,b),cap=1)
case("Count distinct new holders together",A,B,S(a,b),cap=1,guard=True)
case("Existing holder at cap",A,S(a),F("b","A"),S(b),cap=1)
case("Zero holder capacity",A,S(a),cap=0,guard=True)
case("Full exit frees a place",A,B,S(a,b),M("A","B",10),C,S(c),cap=2)
case("Partial move cannot free a place",A,S(a),M("A","B",1),cap=1,guard=True)

group="Transfers"
case("Replace holder at capacity",A,S(a),M("A","B",10),cap=1)
case("Unapproved recipient",A,S(a),M("A","X",10),guard=True)
case("Self transfer",A,S(a),M("A","A",1),guard=True)
case("Spend after full exit",A,S(a),M("A","B",10),M("A","C",1),guard=True)
case("Merge into existing holder at cap",A,B,S(a,b),M("A","B",4),cap=2)
case("Negative and zero quantities",A,S(a),M("A","B",-1),M("A","B",0))

group="Recovery and identity"
case("Corrected deposits after refusal",F("a","B",-1),F("a","A",0),A,S(a))
case("Empty settlement",A,S(),guard=True)
case("Nonpositive gross",A,S(("a",0)),S(("a",-100)),S(a))
case("Rejected applicant can recover deposit",F("z","Z"),S(("z",500)),R("z"))
case("IDs containing separators",event("a:b","c",1,A),event("a","b:c",1,B),S(a,b))
case("Aggregate refunds across offers",A,F("b","A"),F("c","A"),R("a"),S(("b",500),("c",300)),F("d","A",10))
assert len(cases)==60 and all(n==6 for n in Counter(c["group"] for c in cases).values())
assert cases[2]["expected"]==dict(units={"A":6000},refunds={"A":4000000,"B":2000000},escrow={},fees=60000,net=5940000,refused=[])
assert cases[3]["expected"]["escrow"]=={"a":10000000}
assert cases[18]["expected"]["fees"]==2 and cases[19]["expected"]["refused"]==[2]
assert cases[-1]["expected"]["refunds"]=={"A":2200}
# Seeded mixed histories. Start with several real settlements, then interleave
# failures, retries, moves, duplicates and refunds. Persist exact input order.
import random
for seed in range(40):
    rng=random.Random(43100+seed)
    group=["Mixed • authority","Mixed • fees","Mixed • transfers","Mixed • replay"][seed//10]
    p=[100,1,17,5][seed//10]
    rate=rng.choice([1,50,100,500,2500,5000,9999])
    cap=[4,5,2,3][seed//10]
    ids=["A","B","C","D","E","Z"]
    events=[]
    def append(e):
        i=len(events)
        events.append(event("ab/c" if i%2 else "ab","t"+str(i//4),(i//2)%2,e))
    for j,h in enumerate(ids[:5]):append(F(str(j),h,p*(j+1)*100))
    append(S(("0",100*p),("1",100*p)))
    append(M("A","C",100))
    append(M("B","C",50))
    append(S(("2",100*p)))
    if seed//10==3:events.append(events[-1])
    for j in range(5,25):
        k=str(j)
        h=rng.choice(ids)
        append(F(k,h,p*100))
        append(rng.choice([V,M(rng.choice(ids[:3]),rng.choice(ids),rng.choice([25,50,100])),S((k,p*101)),S((k,0),(k,p))]))
        if j%5==0:append(S((k,p*25),(str(j-1),p*50)))
        elif j%3==0:append(R(k))
        else:append(S((k,p*rng.choice([1,17,50,100]))))
        if j%4==0:append(R(k))
        if j%2==0:events.append(rng.choice(events))
    if seed//10==3 and seed%2:
        events.append([*events[0][:3],"revert",[]])
    case("Mixed history "+str(seed+1),*events,price=p,bps=rate,minimum=0 if seed%2 else p,limit=p*(400 if seed<10 else 4000),cap=cap,eligible=ids[:-1])
assert len(cases)==100
assert sum(c["expected"]=={"error":"conflict"} for c in cases)==7
Path("cases.json").write_text(json.dumps(cases,ensure_ascii=False,separators=(",",":"))+"\n")
print(len(cases),"scored histories,",sum("prefix" in c for c in cases),"paired guards")
