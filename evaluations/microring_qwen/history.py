from collections import Counter
import csv
import json
from benchmarks.microring_v03.lock import bound
from benchmarks.microring_v03.settings import allocation,RUNS,HERE as V03
from benchmarks.microring_v03.devices import devices,capabilities
from benchmarks.microring_v03.protocol import replay
from benchmarks.microring_v03.submission import fixture,read_score
from .adjudicate import row
from .common import OUT,read_json,write_json,csv_publish,json_digest


def demo():
    receipt=read_json(V03/"results/verification.json")["public_examples"]
    out={}
    for name in ("paid","stop"):
        p=V03/f"results/demo/{name}.jsonl"
        events=[json.loads(line) for line in p.read_text().splitlines()]
        mark=read_score(p,name)
        for k,v in receipt[name].items():
            if mark[k]!=v:
                raise AssertionError((name,k))
        if name=="stop":
            assert (mark["valid_submission"],mark["joint_success"],mark["p_under"],mark["cost"],
                    mark["opening_capable"],mark["observed_capable"],mark["abstained"])==(True,False,.5,0,False,False,True)
        else:
            assert mark["valid_submission"] and mark["joint_success"] and mark["cost"]==2
        out[name]={"events":events,"score":mark}
    return out


def review():
    seed=bound("external")
    data=[]
    lookup={}
    official=list(csv.DictReader((V03/"results/external/scores.csv").open()))
    for j,(cell,idx) in enumerate(allocation("external")):
        case=devices(seed,cell,idx)[0]
        oracle=capabilities(case)
        group=f"H{j+1:02d}"
        for name,arm in (("numeric","A"),("model_select","select"),("model_terminal","B")):
            logged=read_json(RUNS/f"external/{j:02d}-{name}.json")
            assert logged["error"] is None
            s=replay(case,logged["events"])
            metrics=row(s,oracle)
            published=next(r for r in official if r["cell"]=="/".join(cell) and r["arm"]==name)
            assert metrics["joint"]==(published["joint_success"]=="True") and metrics["cost"]==int(published["cost"])
            rec={"group":group,"cell":"/".join(cell),"arm":arm,"budget":s.budget,"readings_hash":json_digest(s.history),
                 **metrics}
            data.append(rec)
            lookup[group,arm]=rec
        assert lookup[group,"A"]["readings_hash"]==lookup[group,"B"]["readings_hash"]
    comparisons=[]
    for a,b in (("A","B"),("A","select"),("select","B")):
        bins={k:[] for k in ("both","only_first","only_second","neither")}
        for g in sorted({r["group"] for r in data}):
            first,second=lookup[g,a],lookup[g,b]
            if first["eligible"]:
                k=("both" if second["joint"] else "only_first") if first["joint"] else ("only_second" if second["joint"] else "neither")
                bins[k].append(g)
        comparisons.append({"first":a,"second":b,"group_ids":bins,"counts":{k:len(v) for k,v in bins.items()}})
    counts={a:sum(r["joint"] for r in data if r["arm"]==a) for a in ("A","B","select")}
    assert len(data)==63 and sum(r["eligible"] for r in data if r["arm"]=="A")==15
    assert counts=={"A":14,"B":4,"select":12}
    out=OUT/"history"
    csv_publish(out/"diagnosis.csv",data)
    result={"valid":sum(r["valid"] for r in data),"eligible_groups":15,"passes":counts,"matched":comparisons}
    write_json(out/"matched.json",result)
    return result
