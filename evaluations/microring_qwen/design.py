"""Blinded sample-size calculation based exclusively on independent development groups."""
from collections import Counter,defaultdict
import math
import time
import numpy as np
from scipy.stats import beta
from benchmarks.microring_v03.devices import devices,capabilities
from benchmarks.microring_v03.settings import strata,weight
from .allocation import DEV_SEED,SELECT_SEED,plan
from .experiment import execute
from .common import OUT,read_json,write_json,csv_publish

DESIGN_SEED=8831344
HALFWIDTH=.08
MAX_GROUPS=420
HOURS=2.


def estimates():
    cells=list(strata())
    counts={"/".join(c):48 for c in cells}
    capable=Counter()
    for rec in plan(DESIGN_SEED,counts,offset=400):
        cell=tuple(rec["cell"])
        cs=devices(DESIGN_SEED,cell,rec["index"])
        c=cs[rec["twin_coin"]%len(cs)]
        o=capabilities(c)
        capable[cell]+=any(cost<=rec["budget"] and d>=3.29 and not c.truth["strict"] for cost,d,_ in o.values())
    return {c:capable[c]/48 for c in cells}


def choose():
    pilot=execute("pilot",verify=True)
    prompt=execute("promptcheck",verify=True)
    cb=defaultdict(dict)
    for r in pilot:
        cb[r["group"]][r["arm"]]=r
    paired=[(v["C"]["joint"],v["B"]["joint"]) for v in cb.values() if v["A"]["eligible"]]
    n=len(paired)
    discord=sum(c!=b for c,b in paired)
    # Conservative upper 80th percentile for small-pilot discordance; ignore squared mean gain.
    upper=float(beta.ppf(.8,discord+.5,n-discord+.5))
    need=math.ceil(1.96**2*upper/HALFWIDTH**2)
    rates=estimates()
    e=sum(weight(c)*p for c,p in rates.items())
    counts={c:(6 if c[0]=="S3" else 12) for c in rates}
    counts["S2","high","spectrum"]=18
    counts["S4","mid","spectrum"]=18
    counts["S4","high","spectrum"]=24
    for c in counts:
        if c[0]=="S3" and c[2]=="shared":
            counts[c]=12
    def eff():
        return e**2/sum(weight(c)**2*rates[c]/counts[c] for c in counts)
    timing=[r["seconds"] for r in [*pilot,*prompt] if r["arm"]!="A"]
    seconds_per=float(np.mean(timing))
    extra_requests=21*(3*2+3)  # 3 swapped + 3 repeated terminal, up to 3 selector calls on average.
    cap=min(MAX_GROUPS,int((HOURS*3600/seconds_per-extra_requests)/3))
    cap=max(192,sum(counts.values()),cap)
    while sum(counts.values())+6<=cap and (eff()<need or sum(counts.values())<192):
        c=max(counts,key=lambda c:weight(c)**2*rates[c]*(1/counts[c]-1/(counts[c]+6)))
        counts[c]+=6
    tokens={a:[r["prompt_tokens"] for r in prompt if r["arm"]==a] for a in ("C","D")}
    tables=[{"cell":"/".join(c),"target_weight":weight(c),"development_groups":48,"opening_capable_rate":rates[c],
             "allocated":counts[c],"expected_eligible":counts[c]*rates[c]} for c in counts]
    csv_publish(OUT/"design/allocation.csv",tables)
    result={"pilot_groups":len(cb),"pilot_eligible":n,"discordant":discord,"paired_changes":sum(c-b for c,b in paired),
            "discordance_upper80":upper,"target_halfwidth":HALFWIDTH,"target_effective_eligible":need,
            "numeric_design_groups":48*len(counts),"promptcheck_groups":len(tokens["C"]),
            "promptcheck_invalid":sum(not r["valid"] for r in prompt),
            "mean_prompt_tokens":{a:float(np.mean(v)) for a,v in tokens.items()},
            "mean_inference_seconds":seconds_per,"p90_inference_seconds":float(np.quantile(timing,.9)),
            "resource_hours":HOURS,"resource_group_cap":cap,"groups":sum(counts.values()),
            "expected_natural_eligible":sum(r["expected_eligible"] for r in tables),"effective_eligible":eff(),
            "expected_halfwidth":1.96*math.sqrt(upper/eff()),"expected_inference_hours":seconds_per*(3*sum(counts.values())+extra_requests)/3600,
            "counts":{"/".join(c):n for c,n in counts.items()}}
    write_json(OUT/"design/plan.json",result)
    return result
