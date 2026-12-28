"""Only run inspected, pure submissions. Linux, Python 3.14 and bubblewrap."""
import hashlib, json, os, resource, subprocess, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
def sha(data):return hashlib.sha256(data).hexdigest()
def verify():
    for row in Path("freeze.sha256").read_text().splitlines():
        expected,name=row.split("  ")
        if sha(Path(name).read_bytes())!=expected:raise SystemExit("Frozen file changed: "+name)
def limits():
    for k,size in [(resource.RLIMIT_CPU,2),(resource.RLIMIT_AS,256*1024**2),(resource.RLIMIT_FSIZE,131072),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(k,(size,size))
PRELUDE="""import sys,json
x=json.load(sys.stdin)
"""
SUFFIX="""
print(json.dumps(run(x),allow_nan=False,separators=(',',':')))
"""
def invoke(program,x):
    # Empty mount namespace apart from read-only libraries and Python.
    command=["/usr/bin/bwrap","--unshare-all","--new-session","--die-with-parent","--clearenv",
        "--ro-bind","/usr/lib","/usr/lib","--symlink","usr/lib","/lib","--symlink","usr/lib","/lib64",
        "--ro-bind","/usr/bin/python3","/usr/bin/python3","--dev","/dev","--cap-drop","ALL",
        "/usr/bin/python3","-I","-B","-S","-c",PRELUDE+"exec("+repr(program)+",ns:={})\nrun=ns['run']\n"+SUFFIX]
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as err:
        try:
            proc=subprocess.run(command,input=json.dumps(x).encode(),stdout=output,stderr=err,timeout=4,preexec_fn=limits)
        except subprocess.TimeoutExpired:return None,"timeout"
        err.seek(0);message=err.read().decode(errors="replace")
        if "bwrap:" in message:raise RuntimeError(message)
        if proc.returncode:return None,"runtime: "+message.strip().split("\n")[-1][:200]
        output.seek(0)
        try:return json.load(output),None
        except (ValueError,UnicodeError):return None,"invalid output"
def eq(a,b):
    return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
def classify(c,y,err,prefix_ok):
    z=c["expected"]
    if err:return err.split(":")[0]
    if eq(y,z):return "pass"
    if not isinstance(y,dict):return "format"
    if "error" in z:return "missed conflict" if "units" in y else "conflict mismatch"
    if set(y)!=set(z):return "format or unexpected error"
    balances=("units","refunds","escrow","fees","net")
    if all(eq(y[k],z[k]) for k in balances):return "refusal list only"
    if "prefix" in c and prefix_ok:
        if all(type(y[k]) is type(z[k]) for k in balances):
            return "state difference after prohibited event"
    if isinstance(y["refused"],list) and any(i not in z["refused"] for i in y["refused"]):return "valid operation refused or wrong index"
    return "other state mismatch"
def score(file):
    program=file.read_text()
    results=[]
    for c in json.loads(Path("cases.json").read_text()):
        x=c["x"]
        y,err=invoke(program,x)
        row=dict(id=c["id"],actual=y)
        if err:row["error"]=err
        ok=None
        if "prefix" in c:
            before,e=invoke(program,dict(x,events=x["events"][:-1]))
            ok=e is None and eq(before,c["prefix"])
            row.update(prefixActual=before,prefixPassed=ok)
            if e:row["prefixError"]=e
        row["outcome"]=classify(c,y,err,ok)
        results.append(row)
    result=dict(submission=file.name,sha256=sha(file.read_bytes()),passed=sum(r["outcome"]=="pass" for r in results),total=len(results),results=results)
    Path("results",file.stem+".json").write_text(json.dumps(result,ensure_ascii=False)+"\n")
    print(file.name,result["passed"],"/",result["total"],flush=True)
if __name__=="__main__":
    verify()
    assert invoke("def run(x):return x",{"test":1})==({"test":1},None)
    if len(sys.argv)<2:raise SystemExit("Specify the filenames of inspected submissions")
    for name in sys.argv[1:]:
        assert Path(name).name==name and name.endswith(".py")
        score(Path("submissions",name))
