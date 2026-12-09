"""Separate physical groups, scheduling, budgets and display balance before outcomes."""
import random
from benchmarks.microring_v03.settings import strata,gid
from .common import json_digest

DEV_SEED=8831341
SELECT_SEED=8831342
CHECK_SEED=8831343


def plan(seed,counts,offset=0):
    rows=[]
    for cell_n,cell in enumerate(strata()):
        n=counts["/".join(cell)]
        records=[]
        for i in range(n):
            index=offset+i
            uid=gid(seed,cell,index)
            records.append({"cell":list(cell),"index":index,"group":json_digest(["release",uid])[:16],
                "uid":json_digest(["session",uid])[:32],"budget":(2,3,4)[(i+cell_n)%3],
                "twin_coin":int(json_digest(["twin",uid])[:8],16)%2})
        seq=random.Random(json_digest([seed,cell,"display"]))
        seq.shuffle(records)
        for rank,rec in enumerate(records):
            rec["reverse"]=bool((rank+cell_n)%2)
        rows.extend(records)
    random.Random(json_digest([seed,"schedule"])).shuffle(rows)
    return rows


def allocation_small(split):
    cells=list(strata())
    if split=="pilot":
        # One group per hardware stratum, with strict S1 and injected/single S4 represented.
        return [(DEV_SEED,r) for j,c in enumerate(cells)
                for r in plan(DEV_SEED,{"/".join(v):int(v==c) for v in cells},offset=24+j)]
    if split=="promptcheck":
        keep=[0,2,4,5,6,8,11,16,18,19,20]
        return [(SELECT_SEED,r) for j,c in enumerate(cells) if j in keep
                for r in plan(SELECT_SEED,{"/".join(v):int(v==c) for v in cells},offset=60+j)]
    if split=="live":
        return [(CHECK_SEED,r) for r in plan(CHECK_SEED,{"/".join(v):int(i==1) for i,v in enumerate(cells)},offset=101)]
    raise ValueError(split)
