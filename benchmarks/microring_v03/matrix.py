"""Atomic deterministic shards. Sessions are encoded as lossless per-case event tables."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
import time
from benchmarks.microring_v02.common import encode,json_digest,read_json,write_json
from benchmarks.microring_v02.runner import iter_gzip,write_gzip
from .devices import capabilities,devices
from .judge import score
from .lock import LOCK,bound
from .participant import Fitter
from .protocol import perform,replay
from .settings import BUDGETS,HERE,METHODS,OUT,RUNS,SEEDS,allocation,gid,sequences,COST


def selection():
    return read_json(HERE/"results/design/selected.json")


def schedule(case,cell):
    result=[(b,m) for b in BUDGETS for m in METHODS]
    if cell[0]=="S3":
        for seq in sequences(4):
            if all(a in case.start["actions"] for a in seq):
                result.append((sum(COST[a] for a in seq),"probe:"+",".join(seq)))
    return result


def run_device(case,cell,config):
    oracle=capabilities(case)
    fit=Fitter(case.start,config["rule"])
    table,lookup=[],{}
    def ref(event):
        encoded=encode(event)
        if encoded not in lookup:
            lookup[encoded]=len(table)
            table.append(event)
        return lookup[encoded]
    data=[]
    identical={}
    for budget,method in schedule(case,cell):
        uid=json_digest([case.device,budget,method,"session"])[:32]
        session,opening=perform(case,budget,method,fit,config["orders"],uid)
        r=score(session,oracle)
        if method!="always_dual":
            key=(frozenset(session.history),session.spent)
            signature=ref(session.answer)
            if identical.setdefault(key,signature)!=signature:
                raise ValueError("identical evidence changed the terminal prediction")
        old=fit.answer(session.history,session.spent,"legacy")
        data.append(dict(budget=budget,method=method,uid=uid,order=opening,score=r,
                         old=ref(old),events=[ref(e) for e in session.events[1:]]))
    return dict(device=case.device,opening_sha256=json_digest(case.start),frames=case.observed,table=table,runs=data)


def write_part(spec):
    path,split,seed,entries,digest=spec
    config=selection()
    def stream():
        yield {"configuration":digest,"allocation":entries}
        for cell,index in entries:
            for case in devices(seed,cell,index):
                yield dict(cell=cell,index=index,**run_device(case,cell,config))
    write_gzip(path,stream(),private=True)
    return str(path)


def parts(split):
    seed=bound(split) if split=="sealed" else SEEDS[split]
    config=selection()
    cells=allocation(split)
    sources={p.name:p.read_bytes().hex() for p in HERE.glob("*.py") if p.name in (
        "matrix.py","devices.py","protocol.py","participant.py","judge.py","settings.py")}
    digest=json_digest([split,seed,sources,config,read_json(LOCK)["mapping"] if split=="sealed" else None])
    root=RUNS/(split+"-"+digest[:18])
    return [(root/f"part-{k:04d}.jsonl.gz",split,seed,cells[k:k+8],digest) for k in range(0,len(cells),8)]


def header(head,digest,entries):
    if encode(head)!=encode({"configuration":digest,"allocation":entries}):
        raise ValueError("shard belongs to another allocation or version")


def run(split,workers):
    specs=parts(split)
    todo=[s for s in specs if not s[0].exists()]
    start=time.monotonic()
    specs[0][0].parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with ProcessPoolExecutor(workers) as pool:
        for i,_ in enumerate(pool.map(write_part,todo),1):
            if i==1 or i%30==0:
                print(f"{split} new shards {i}/{len(todo)}",flush=True)
    return {"split":split,"groups":len(allocation(split)),"shards":len(specs),"resumed":len(specs)-len(todo),
            "seconds":round(time.monotonic()-start,3)}


def unpack(case,record,run):
    from .protocol import Session
    start=Session(case,run["budget"],run["uid"]).start
    return [start,*[record["table"][i] for i in run["events"]]]


def rows_part(spec,verify=False,trace=False):
    path,split,seed,entries,digest=spec
    stream=iter_gzip(path)
    header(next(stream),digest,entries)
    rows=[]
    traces=[]
    for cell,index in entries:
        for case in devices(seed,cell,index):
            rec=next(stream)
            if (tuple(rec["cell"]),rec["index"],rec["device"])!=(cell,index,case.device):
                raise ValueError("wrong or missing device")
            if rec["opening_sha256"]!=json_digest(case.start) or encode(rec["frames"])!=encode(case.observed):
                raise ValueError("exogenous frame mismatch")
            oracle=capabilities(case)
            expected=schedule(case,cell)
            if expected!=[(r["budget"],r["method"]) for r in rec["runs"]]:
                raise ValueError("duplicate or incomplete session matrix")
            group=json_digest(["results",case.group])[:18]
            item=json_digest(["item",case.device])[:18]
            for run in rec["runs"]:
                mark=run["score"]
                if verify:
                    s=replay(case,unpack(case,rec,run))
                    if encode(score(s,oracle))!=encode(mark):
                        raise ValueError("independent scoring mismatch")
                    old_events=[*s.events[:-2],rec["table"][run["old"]],s.events[-1]]
                    old_score=score(replay(case,old_events),oracle)
                    old_p,old_v=old_score["p_under"],old_score["verdict"]
                else:
                    old=rec["table"][run["old"]]
                    old_p,old_v=old["p_under"],old["verdict"]
                rows.append({**mark,"cell":cell,"group":group,"case":item,"method":run["method"],
                             "initial_plan":run["order"],"old_p":old_p,"old_verdict":old_v,
                             "true_under":case.truth["branch"]=="under","level":cell[1],"mode":cell[2]})
            if trace:
                traces.extend(select_traces(case,rec,group))
    if next(stream,None) is not None:
        raise ValueError("unexpected devices at end of shard")
    return rows,traces


def select_traces(case,rec,group):
    result=[]
    for b in (2,4):
        subset={r["method"]:r for r in rec["runs"] if r["budget"]==b}
        e,f=subset["eig"],subset["fixed"]
        d=e["score"]["field_rmse"]-f["score"]["field_rmse"]
        label="benefit" if d < -1e-5 else "failure" if d > 1e-5 else None
        if label:
            result.append((label,abs(d),{"difference":d,"budget":b,"eig":unpack(case,rec,e),
                                         "fixed":unpack(case,rec,f)}))
    return result


def records(split,workers,verify=False,trace=False):
    specs=parts(split)
    result=[]
    best={}
    with ProcessPoolExecutor(workers) as pool:
        for rows,traces in pool.map(partial(rows_part,verify=verify,trace=trace),specs):
            result.extend(rows)
            for label,size,example in traces:
                if label not in best or size>best[label][0]:
                    best[label]=(size,example)
    if trace:
        for label,(_,example) in best.items():
            write_json(OUT/split/(label+"-trajectory.json"),example)
    return result
