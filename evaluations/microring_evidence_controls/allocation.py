"""Private assignment scheduling. Truth-based stress strata are isolated from the main estimates."""
import random
from collections import Counter
from benchmarks.microring_v03.settings import strata,gid
from .common import json_digest

DEV=9376501
CAL=9376502
PILOT=9376503
LIVE=9376504
MODELCAL=9376505
STRESS=("split_strong_local","split_weaker_local","split_plausible_unseen","boundary","strict_no_phase",
        "independent_reference","critical_weak","shared_joint_affordable")


def record(seed,cell,index,budget,panel):
    physical=gid(seed,cell,index)
    return {"cell":list(cell),"index":index,"budget":budget,"group":json_digest(["controls/group",physical])[:18],
            "uid":json_digest(["controls/session",physical])[:30],"coin":int(physical[-3:],16)%2,"panel":panel}


def assign(seed,counts,offset,panel):
    rows=[]
    for j,cell in enumerate(strata()):
        n=counts["/".join(cell)]
        rows.extend(record(seed,cell,offset+i,2+(j+i)%3,panel) for i in range(n))
    return balance(seed,rows)


def balance(seed,rows):
    buckets={}
    for r in rows:
        buckets.setdefault(r.get("stress","/".join(r["cell"])),[]).append(r)
    for k,subset in buckets.items():
        random.Random(json_digest([seed,"order",k])).shuffle(subset)
        for i,rec in enumerate(subset):
            rec["reverse"]=bool(i%2)
    random.Random(json_digest([seed,"schedule"])).shuffle(rows)
    return rows


def public_split(name):
    if name in ("development","calibration"):
        seed=DEV if name=="development" else CAL
        counts={"/".join(c):(36 if c[0]=="S4" else 12) for c in strata()}
        return [(seed,r) for r in assign(seed,counts,120,name)]
    if name=="modelcal":
        cells=list(strata())
        records=[]
        for i in range(36):
            c=cells[i%len(cells)]
            records.append(record(MODELCAL,c,41+2*i,2+i%3,name))
        for i in range(24):
            c=("S4",("low","mid")[i%2],"spectrum")
            records.append(record(MODELCAL,c,200+2*i,2+i%3,name))
        return [(MODELCAL,r) for r in balance(MODELCAL,records)]
    if name=="live":
        return [(LIVE,r) for r in assign(LIVE,{"/".join(c):int(i==1) for i,c in enumerate(strata())},7,name)]
    if name=="pilot":
        rows=[]
        for j,c in enumerate(strata()):
            rec=record(PILOT,c,20+j,2+j%3,name)
            rec["reverse"]=bool(j%2)
            rows.append(rec)
        return [(PILOT,r) for r in rows]
    raise ValueError(name)
