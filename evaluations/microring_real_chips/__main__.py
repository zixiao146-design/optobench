"""Root entry points for the frozen external evaluation."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import tempfile
import time
from .acquire import HERE,STATE,DEFAULT,archive,atomic,download,hashes,inventory
from .members import selected
from .binding import build,create_key,digest
from .scores import read,score
from .participant import evaluate

PUBLISHED=HERE/"results"
BOUND=STATE/"blind"
RUNS=STATE/"runs"
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def checks(base):
    return {str(p.relative_to(base)):sha(p) for p in sorted(base.rglob("*")) if p.is_file()}
def fixed():
    cfg=read(HERE/"freeze.json");lock=read(BOUND/"binding.json")
    if digest(lock)!=cfg["binding"] or digest(read(BOUND/"map.json"))!=cfg["mapping"]:raise ValueError("binding differs")
    return lock
def roster():
    return sorted(fixed()["inputs"])
def blind():
    create_key()
    if (HERE/"freeze.json").exists():
        fixed()
        return {"verified":len(roster())}
    m=build(BOUND)
    from evaluations.microring_qwen.experiment import identity
    raw={k:hashes(archive(k)) for k in DEFAULT}
    for key,v in raw.items():
        from .acquire import SOURCES
        spec=SOURCES[key]["files"][0]
        if any(v[f]!=spec[f] for f in ("bytes","md5","sha256") if f in spec):raise ValueError("archive changed")
    mbr=selected(True)
    config={"schema":1,"model":identity(),"samples":m["sessions"],"candidate_rows":m["windows"],
        "binding":digest(m),"mapping":m["mapping"],"hmac_key_commitment":sha(STATE/"binding-key.bin"),
        "raw":raw,"selected_members":digest(mbr),
        "code":{p.name:sha(p) for p in sorted(HERE.glob("*.py"))},
        "inputs":{p.name:sha(p) for p in [HERE/"sources.json",HERE/"members.json",HERE/"preregistration.md",HERE/"design.md"]},
        "history":sha(HERE.parents[1]/"docs/microring-exam/freeze.json")}
    atomic(HERE/"freeze.json",config)
    return {k:config[k] for k in ("samples","candidate_rows","binding","mapping")}
def one(uid,i,verify=False):
    obs=read(BOUND/"inputs"/(uid+".json"))
    lock=read(BOUND/"binding.json")
    if digest(obs)!=lock["inputs"][uid]:raise ValueError("input file changed")
    folder=RUNS/uid;path=folder/"group.json"
    if path.exists() and not verify:
        if read(path)["input"]!=digest(obs):raise ValueError("input changed")
        return
    begin=time.monotonic()
    arms=evaluate(obs,folder,bool(i%2),verify)
    body={"input":digest(obs),"arms":arms,"seconds":0}
    if verify:
        orig=read(path);body["seconds"]=orig["seconds"]
        if digest(orig)!=digest(body):raise ValueError("replayed answers differ: "+uid)
    else:
        body["seconds"]=round(time.monotonic()-begin,6);atomic(path,body)
def run():
    from evaluations.microring_qwen.experiment import identity
    if identity()!=read(HERE/"freeze.json")["model"]:raise ValueError("wrong Ollama model")
    ids=roster();RUNS.mkdir(parents=True,exist_ok=True);stop=False
    def handler(*_):
        nonlocal stop
        stop=True
    with (STATE/"run.lock").open("a") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        signal.signal(signal.SIGTERM,handler);signal.signal(signal.SIGINT,handler)
        for i,uid in enumerate(ids):
            one(uid,i)
            if i==0 or (i+1)%10==0 or stop:print(f"committed {i+1}/{len(ids)}",flush=True)
            if stop:raise SystemExit(130)
    return {"completed":len(ids)}
def publish(out,examples=True):
    fixed()
    s=score(BOUND,RUNS,out)
    if examples:
        eligible_ids=set(fixed()["inputs"])
        candidates=[r for r in read(BOUND/"map.json") if r["id"] in eligible_ids and r["window_role"]=="fixed_power"]
        # Select examples by physical qualification; include any discrepancy in the archived answers.
        for name,elig in [("engineered",[r for r in candidates if r["split_gold"]=="engineered"]),
                          ("coherent",[r for r in candidates if r["branch_gold"] is not None]),
                          ("published",[r for r in candidates if r["src"]=="7894620" and r.get("author")=="resolved-doublet"])]:
            if not elig:continue
            r=elig[0];uid=r["id"];folder=RUNS/uid
            atomic(out/"examples"/(name+".json"),{"id":uid,"source":r["src"],"member":r["member"],"truth":r,
                "input":read(BOUND/"inputs"/(uid+".json")),"target":read(BOUND/"judge"/(uid+".json")),
                "group":read(folder/"group.json"),"wire":{p.name:read(p) for p in sorted(folder.glob("Q*.json"))},
                "reverse":roster().index(uid)%2==1})
    wires={f"{u}/{p.name}":sha(p) for u in roster() for p in (RUNS/u).glob("*.json")}
    atomic(out/"ledger.json",{"files":len(wires),"digest":digest(wires)})
    return {k:s[k] for k in ("sessions","arm_submissions","legal","requests")}
def example(name):
    e=read(PUBLISHED/"examples"/(name+".json"))
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)
        for k,v in e["wire"].items():atomic(f/k,v)
        result=evaluate(e["input"],f,e["reverse"],True)
    if digest(result)!=digest(e["group"]["arms"]):raise ValueError("example differs")
    return {"id":e["id"],"source":e["source"],"arms":{a:[v["answer"]["verdict"],v["answer"]["model"]] if v["answer"] else v["error"] for a,v in result.items()}}
def smoke():
    import numpy as np
    from .observations import observation
    from benchmarks.microring_v03.participant import Fitter
    from evaluations.microring_evidence_controls.packet import packet,predictive_check,ORIGINAL
    from evaluations.microring_evidence_controls.rules import features,decide
    x=np.linspace(-400,400,801);p=1-.6/(1+(x/24)**2)
    obs,t=observation(x,p,400);start=obs["start"];fit=Fitter(start);fit.forecast["phase_near"]=np.empty((4,0))
    for kind in ("old","extra"):
        both=[]
        for order in (ORIGINAL,tuple(reversed(ORIGINAL))):
            body=packet(start,{},fit,kind,order,predictive_check(start,{}))
            view=json.loads(body["messages"][1]["content"]);cfg=read(HERE.parent/"microring_evidence_controls/results/design/plan.json")["rule"]
            both.append(decide(features(view,cfg["exponent"],cfg["cv_weight"]),"R"+kind,cfg))
        if both[0]!=both[1]:raise ValueError("order altered rule")
    assert all(not any(abs(float(v)-h)<t["guard"] for v in start["initial"]["x"]) for h in t["x"])
    return {"synthetic_format_fixture":True,"held":len(t["x"]),"rule_swap":"identical"}
def independent(out):
    from .audit import independent_review
    return independent_review(out)
def devprobe():
    from benchmarks.microring_v03.protocol import Session
    from benchmarks.microring_v03.participant import Fitter
    from evaluations.microring_evidence_controls.allocation import public_split
    from evaluations.microring_evidence_controls.trial import prepare,quality
    from evaluations.microring_evidence_controls.packet import packet,predictive_check
    from evaluations.microring_qwen.experiment import identity,exchange
    seed,rec=public_split("live")[0]
    _,fit,s,*_=prepare(seed,rec)
    folder=Path(tempfile.mkdtemp(prefix="microring-real-dev-request-"))
    body=packet(s.start,s.history,fit,"extra",cv=predictive_check(s.start,s.history))
    saved=exchange(folder,"dev",body,False);ans,nt,_=quality(saved)
    return {"identity":identity(),"prompt_tokens":nt,"valid":True,"decision":ans,"seconds":saved["seconds"],"ledger":str(folder)}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["download","verify-download","inventory","freeze","smoke","run","score","review","example","dev-probe","search"])
    parser.add_argument("--out",type=Path);parser.add_argument("--name",default="engineered")
    a=parser.parse_args()
    if a.command in ("download","verify-download"):
        verify=a.command=="verify-download";download(verify=verify);print("selected members",len(selected(verify)));return
    if a.command=="inventory":
        rows=inventory();out=a.out or STATE/"inventory.json";atomic(out,rows)
        result={"archives":len(DEFAULT),"members":len(rows),"selective_members":len(read(HERE/"members.json")),"out":str(out)}
    elif a.command=="freeze":result=blind()
    elif a.command=="run":result=run()
    elif a.command=="score":result=publish(a.out or PUBLISHED)
    elif a.command=="review":
        if a.out is None:parser.error("review requires a new --out directory")
        result=independent(a.out)
    elif a.command=="smoke":result=smoke()
    elif a.command=="dev-probe":result=devprobe()
    elif a.command=="example":result=example(a.name)
    else:
        from .search import search
        result=search()
    print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
if __name__=="__main__":main()
