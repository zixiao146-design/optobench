"""Replay additional reader disagreements from the original committed responses, after scoring."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from ..artifacts import public_example
from ..common import HERE, STATE, QARMS, file_digest, read_json, write_json, csv_publish
from ..analysis import Panel

OUT=HERE/"results/reader-cases"
NAMES=("qwen-only-vs-threshold","rule-split-gain","rule-split-regression","rule-split-both-missed","budget-only-no-alert")


def applies(name,g):
    a=g["A"]
    if name==NAMES[0]:
        return a["eligible"]=="True" and g["Qold"]["joint"]=="True" and g["Rold"]["joint"]=="False"
    if a["budget_split"]!="True":
        return False
    expanded=g["Rextra"]["model"]=="mismatch"
    original=g["Rold"]["model"]=="mismatch"
    if name==NAMES[-1]:
        return a["visible_split"]=="False" and not expanded and g["Qextra"]["model"]!="mismatch"
    return (expanded,original)==dict(zip(NAMES[1:4],((True,False),(False,True),(False,False))))[name]


def publish(dest):
    blind=HERE/"results/blind"
    groups=defaultdict(dict)
    with (blind/"groups.csv").open(encoding="utf8",newline="") as stream:
        for r in csv.DictReader(stream):
            groups[r["group"]][r["arm"]]=r
    archive=read_json(blind/"archive.json")["groups"]
    folder=dest/"examples"
    index={}
    for name in NAMES:
        candidates=sorted((g["A"]["panel"]!="main",k) for k,g in groups.items() if applies(name,g))
        index[name]={"main_events":sum(not stress for stress,_ in candidates),"stress_events":sum(stress for stress,_ in candidates),
                     "group":None}
        if not candidates:
            continue
        _,k=candidates[0]
        index[name]["group"]=k
        raw=STATE/"blind"/k
        for file,digest in archive[k].items():
            assert file_digest(raw/file)==digest
        bundle=read_json(raw/"group.json")
        calls={a:{"intent":read_json(raw/(a+".intent.json")),"response":read_json(raw/(a+".json"))} for a in QARMS}
        selected=("A","Min","Qold","Rold","Qsingle","Rsingle","Qextra","Rextra","Qecho")
        obj={"group":k,"criterion":name,"numeric_events":bundle["numeric_events"],"model_calls":calls,
             "submissions":{a:bundle["arms"][a]["answer"] for a in selected},
             "judge":{a:bundle["arms"][a]["score"] for a in selected}}
        write_json(folder/(name+".json"),obj)
    write_json(folder/"index.json",index)
    entries=[r for g in groups.values() for r in g.values()]
    rates=[]
    for label in ("main","stress"):
        p=Panel(entries,label)
        for arm in ("Qold","Min","Rold","Qsingle","Rsingle","Qextra","Rextra","Qecho"):
            den=p.arr(arm,lambda r:True)
            for event,fn in (("unique_p_half",lambda v,r:v==.5),
                             ("unique_p_opposes_direction",lambda v,r:v!=.5 and (v>.5)!=(r["verdict"]=="under"))):
                x=p.arr(arm,lambda r:r["valid"]=="True" and r["unique"]=="True" and fn(float(r["p"]),r))
                rates.append(dict(panel=label,arm=arm,event=event,**p.rate(x,den)))
    csv_publish(dest/"probability-verdict.csv",rates)
    return index


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("publish","replay"))
    p.add_argument("--name",choices=NAMES,default=NAMES[0])
    p.add_argument("--out",type=Path,default=OUT)
    args=p.parse_args()
    val=publish(args.out) if args.stage=="publish" else public_example(args.name,args.out)
    print(json.dumps(val,sort_keys=True,ensure_ascii=False))
