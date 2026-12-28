from score import *
verify()
cases=json.loads(Path('cases.json').read_text())
source=Path('controls/check.py').read_text()
score(Path('controls/check.py'))
control=json.loads(Path('results/check.json').read_text())
assert control['passed']==100
assert all(t.get("prefixPassed",True) for t in control["results"])
for number,old,new in [(4,'gross-fee>=','gross>='),(8,'gross+accepted','gross'),(19,'+5000','+4999'),(32,'len(ids)==len(args)','True'),(39,'event[:3]','event[1:3]'),(44,'len(holders|set(units))','1')]:
    case=cases[number-1]
    y,e=invoke(source.replace(old,new),case['x'])
    print(number,old,classify(case,y,e,True))
    assert not eq(y,case['expected'])
