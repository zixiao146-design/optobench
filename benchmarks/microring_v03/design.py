"""Development-only fitting, calibration and independent fixed-order tournament."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import time
import numpy as np
from scipy.special import expit,logit
from benchmarks.microring_v02.common import write_json,read_json
from benchmarks.microring_v02.report import csv_publish
from .devices import devices,capabilities,reference_checks
from .judge import score
from .participant import Fitter,confidence
from .protocol import Session,perform
from .settings import (ACTIONS,BUDGETS,COST,OUT,SEEDS,allocation,sequences,weight)

DELTA=.25*.05
GRID_MARGIN=(0.,.25,.5,1.,2.)
GRID_TEMP=(1.,2.,4.)
GRID_CUT=(.80,.90,.95,.975,.99,.999)


def parallel(func,jobs,workers):
    if workers==1:
        return list(map(func,jobs))
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(func,jobs,chunksize=4))


def calibration_case(job):
    split,cell,index=job
    rows=[]
    cases=devices(SEEDS[split],cell,index)
    for case in cases:
        f=Fitter(case.start)
        s,_=perform(case,4,"expert",f,{},"dev")
        oracle=capabilities(case)
        r=score(s,oracle)
        rows.append(dict(p=f.raw(s.history),depth=f.fits[0].params[1]**2,
                         noise=f.inst["power_sigma"]+f.inst["power_floor"],y=int(case.truth["branch"]=="under"),
                         can=r["opening_capable"],seen=r["observed_capable"],weight=weight(cell)/len(cases),
                         cell=cell,group=case.group))
    return rows


def calibrate(workers):
    def array(split):
        jobs=[(split,c,i) for c,i in allocation(split)]
        rows=[r for batch in parallel(calibration_case,jobs,workers) for r in batch]
        per={c:sum(1 for x,_ in allocation(split) if x==c) for c,_ in allocation(split)}
        return {k:np.array([r[k]/per[r["cell"]] if k=="weight" else r[k] for r in rows])
                for k in ("p","depth","noise","y","can","seen","weight")}
    def rate(w,mask,event):
        return float(np.sum(w*mask*event)/np.sum(w*mask))
    train=array("development")
    cov=rate(train["weight"],train["can"],np.maximum(train["p"],1-train["p"])>=.95)
    target=.9*cov
    data=array("calibration")
    w,y,can,seen=(data[k] for k in ("weight","y","can","seen"))
    odds=logit(np.clip(data["p"],1e-14,1-1e-14))
    results=[]
    for margin in GRID_MARGIN:
        factor=np.maximum(0,1-margin*data["noise"]/np.maximum(data["depth"],1e-12))
        for temp in GRID_TEMP:
            p=expit(odds*factor/temp)
            ece=0.
            for lo in np.arange(0,1,.1):
                mask=(p>=lo)&(p<(lo+.1) if lo<.89 else p<=1)
                ece+=abs(float(np.sum(w[mask]*(p[mask]-y[mask]))))
            for cut in GRID_CUT:
                single=np.maximum(p,1-p)>=cut
                results.append(dict(power_margin=margin,temperature=temp,threshold=cut,
                                    coverage=rate(w,can,single),unsupported=rate(w,~seen,single),
                                    brier=float(w@(p-y)**2),ece=ece,
                                    correct_unique=rate(w,can,single*((p>.5)==y))))
    viable=[r for r in results if r["coverage"]>=target]
    best=min(viable,key=lambda r:(r["unsupported"],r["brier"],-r["correct_unique"],-r["coverage"]))
    csv_publish(OUT/"design/calibration-grid.csv",results)
    return dict(rule={k:best[k] for k in ("power_margin","temperature","threshold")},
                selected=best,minimum_coverage=target,development_legacy_coverage=cov,
                groups_development=len(allocation("development")),groups_calibration=len(allocation("calibration")))


def tournament_case(job):
    split,cell,index,rule=job
    sums=defaultdict(lambda:[0.,0.])
    cases=devices(SEEDS[split],cell,index)
    for case in cases:
        f=Fitter(case.start,rule)
        oracle=capabilities(case)
        histories={}
        names=tuple(case.start["actions"])
        for size in range(len(names)+1):
            for combo in combinations(names,size):
                spent=sum(COST[a] for a in combo)
                if spent>4:
                    continue
                s=Session(case,4,"tournament")
                for a in combo:
                    s.exchange(f.request(a,s.history))
                s.exchange({"type":"stop"})
                s.exchange(f.answer(s.history,spent))
                histories[frozenset(combo)]=(score(s,oracle)["field_rmse"],f.stop(s.history))
        for b in BUDGETS:
            for k,path in enumerate(sequences(b)):
                for stopping in (False,True):
                    observed=frozenset()
                    for a in path:
                        if stopping and histories[observed][1]:
                            break
                        if a in names:
                            observed=observed.union((a,))
                    stored=sums[b,k,stopping]
                    stored[0]+=histories[observed][0]/len(cases)
                    stored[1]+=sum(COST[a] for a in observed)/len(cases)
    return cell,dict(sums)


def tournament(split,rule,workers):
    result=parallel(tournament_case,[(split,c,i,rule) for c,i in allocation(split)],workers)
    means=defaultdict(lambda:np.zeros(2))
    counts={c:sum(cc==c for cc,_ in result) for c,_ in result}
    for cell,sub in result:
        for key,pair in sub.items():
            means[key]+=weight(cell)/counts[cell]*np.array(pair)
    rows=[]
    for (b,k,stop),(e,cost) in means.items():
        rows.append(dict(budget=b,index=k,order=",".join(sequences(b)[k]),stopping=stop,
                         field_rmse=float(e),cost=float(cost)))
    for row in rows:
        others=[r for r in rows if (r["budget"],r["stopping"])==(row["budget"],row["stopping"])]
        row["pareto"]=not any(r["cost"]<=row["cost"] and r["field_rmse"]<=row["field_rmse"]
                              and (r["cost"]<row["cost"] or r["field_rmse"]<row["field_rmse"]) for r in others)
    csv_publish(OUT/f"design/{split}-candidates.csv",rows)
    return rows


def development(workers):
    start=time.monotonic()
    cal=calibrate(workers)
    tournament("development",cal["rule"],workers)
    table=tournament("validation",cal["rule"],workers)
    orders={}
    for b in BUDGETS:
        eligible=[r for r in table if r["budget"]==b and r["stopping"]]
        best=min(eligible,key=lambda r:(round(r["field_rmse"],12),round(r["cost"],12),r["index"]))
        cheap=min((r for r in eligible if r["field_rmse"]<=best["field_rmse"]+DELTA),
                  key=lambda r:(round(r["cost"],12),round(r["field_rmse"],12),r["index"]))
        orders[str(b)]={k:list(sequences(b)[r["index"]]) for k,r in (("best",best),("cheap",cheap))}
    result={**cal,"orders":orders,"delta":DELTA,"candidate_counts":[len(sequences(b)) for b in BUDGETS],
            "validation_groups":len(allocation("validation"))}
    write_json(OUT/"design/selected.json",result)
    return {"seconds":round(time.monotonic()-start,2),**result}


def pilot():
    started=time.monotonic()
    deltas=[]
    changes=0
    diff=[]
    frame=[]
    for cell,i in allocation("pilot"):
        case=devices(SEEDS["pilot"],cell,i)[0]
        f=Fitter(case.start)
        o=capabilities(case)
        s,_=perform(case,4,"eig",f,{},"pilot")
        control,_=perform(case,4,"near",f,{},"pilot-near")
        deltas.append(score(s,o)["field_rmse"]-score(control,o)["field_rmse"])
        for h in ({},s.history):
            left=4-sum(COST[a] for a in h)
            p,v=f.plan(h,left,17)
            q,w=f.plan(h,left,65)
            changes+=p!=q
            diff.append(abs(w-v))
        frame.append({"cell":"/".join(cell),"near":o[("phase_near",)][1],"reference":o[("reference",)][1],
                      "cost":s.spent,"phase_sigma":f.inst["phase_sigma"]})
    csv_publish(OUT/"design/pilot.csv",frame)
    result={"physics":reference_checks(),"groups":len(deltas),"seconds":round(time.monotonic()-started,3),
            "mean_cost":float(np.mean([r["cost"] for r in frame])),
            "approximation":{"checks":len(diff),"changed_sequences":changes,"max_abs_utility_bits":max(diff)},
            "rough_paired_halfwidth_n64":float(1.96*np.std(deltas,ddof=1)/8),
            "zero_events_upper95_n64":float(1-.025**(1/64))}
    write_json(OUT/"design/pilot.json",result)
    return result
