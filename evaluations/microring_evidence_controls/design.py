"""Independent numerical development and calibration. No past blind outcomes are inputs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import math
import numpy as np
from scipy.stats import beta
from benchmarks.microring_v03.settings import strata,weight
from evaluations.microring_qwen.messages import ORIGINAL
from .allocation import public_split,STRESS
from .trial import prepare,decode
from .packet import packet
from .judge import visible_distance
from .rules import features,decide,DEFAULT
from .common import STATE,OUT,read_json,write_json,csv_publish


def document(sample):
    seed,rec=sample
    case,f,s,cv,oracle,labels,timing=prepare(seed,rec)
    values={}
    for name in ("single","old","extra"):
        view=decode(packet(s.start,s.history,f,name,ORIGINAL,cv))
        for exponent in (.5,1.):
            for fraction in ((.25,.5,.75) if name=="extra" else (.5,)):
                values[f"{name}/{exponent}/{fraction}"]=features(view,exponent,fraction)
    alt=None
    if case.truth["split_injected"] and rec["index"]%6==0:
        alt=visible_distance(case,s,independent=True)
    return {"cell":"/".join(rec["cell"]),"group":rec["group"],"budget":rec["budget"],**labels,
            **timing,"alternate_visible_distance":alt,"features":values}


def design_data():
    for split in ("development","calibration"):
        path=STATE/(split+".json")
        if not path.exists():
            with ProcessPoolExecutor(max_workers=4) as pool:
                rows=list(pool.map(document,public_split(split)))
            write_json(path,rows,private=True)
    return [read_json(STATE/(s+".json")) for s in ("development","calibration")]


def get(r,k,c):
    frac=c["cv_weight"] if k=="extra" else .5
    return r["features"][f'{k}/{c["exponent"]}/{frac}']


def masses(rows):
    n=Counter(r["cell"] for r in rows)
    return np.array([weight(tuple(r["cell"].split("/")))/n[r["cell"]] for r in rows])


def calibrate(dev,cal):
    wd=masses(dev);wc=masses(cal)
    def brier(rows,w,conf):
        return sum(m*(decide(get(r,"old",conf),"Rold",conf)["p_under"]-int(r["true_under"]))**2 for m,r in zip(w,rows))
    grid=[]
    for e,t in product((.5,1.),(.5,1.,2.,4.,8.,16.,32.)):
        c={**DEFAULT,"exponent":e,"temperature":t}
        grid.append((brier(dev,wd,c),-e,t))
    _,neg_e,_=min(grid)
    cfg={**DEFAULT,"exponent":-neg_e}
    cfg["temperature"]=min((brier(cal,wc,{**cfg,"temperature":t}),t) for t in (.5,1.,2.,4.,8.,16.,32.))[1]
    def cutoff_value(cut):
        c={**cfg,"cut":cut}
        correct=harm=0.
        for r,m in zip(cal,wc):
            d=decide(get(r,"old",c),"Rold",c)
            unique=d["verdict"]!="undetermined"
            ok=r["sufficient"] and (d["verdict"]=="under")==r["true_under"]
            correct+=m*(unique and ok)
            harm+=m*(unique and not ok)
        return (correct-3*harm,cut)
    cfg["cut"]=max(cutoff_value(v) for v in (.55,.65,.75,.85,.90,.95,.98,.995))[1]
    def fit_gate(rows,w,k,base):
        arm={"single":"Rsingle","old":"Rold","extra":"Rextra"}[k]
        key={"single":"bad_rms","old":"old_cut","extra":"extra_cut"}[k]
        f=[get(r,k,base) for r in rows]
        scores=[x["single_rms" if k=="single" else "gain"] for x in f]
        candidates=sorted({0.,1e12,*[v for v in scores if v is not None]})
        single=np.array([not r["injected"] for r in rows])
        pos=np.array([r["budget_split"] for r in rows])
        best=None
        for cut in candidates:
            if cut<0:
                continue
            c={**base,key:cut}
            alert=np.array([decide(x,arm,c)["model"]=="mismatch" for x in f])
            false=float(w@(alert&single)/(w@single))
            if false>.05+1e-12 or alert[single].mean()>.05+1e-12:
                continue
            recall=float(w@(alert&pos)/(w@pos)) if pos.any() else 0.
            rank=(recall,-false,cut)
            if best is None or rank>best[0]:
                best=(rank,cut)
        if best is None:
            raise ValueError("no feasible calibrated operating point")
        return best[1],best[0][0]
    cfg["bad_rms"],_=fit_gate(cal,wc,"single",cfg)
    cfg["old_cut"],_=fit_gate(cal,wc,"old",cfg)
    choices=[]
    for frac in (.25,.5,.75):
        _,recall=fit_gate(dev,wd,"extra",{**cfg,"cv_weight":frac})
        choices.append((recall,-abs(frac-.5),frac))
    cfg["cv_weight"]=max(choices)[2]
    cfg["extra_cut"],_=fit_gate(cal,wc,"extra",cfg)
    return cfg


def make():
    dev,cal=design_data()
    cfg=calibrate(dev,cal)
    validated=[r for r in dev+cal if r["alternate_visible_distance"] is not None]
    crossed=sum((r["visible_model_distance"]>=3.29)!=(r["alternate_visible_distance"]>=3.29) for r in validated)
    # Precision accrues within the original cell weights. Separate stress groups have no main weight.
    counts={c:(6 if c[0]=="S3" else 12) for c in strata()}
    rates={}
    for c in counts:
        rr=[r for r in dev if r["cell"]=="/".join(c)]
        rates[c]=[np.mean([r["budget_split"] for r in rr]),np.mean([not r["sufficient"] for r in rr])]
    def projected(j):
        return sum(counts[c]*rates[c][j] for c in counts)
    while projected(0)<100:
        c=max((c for c in counts if c[0]=="S4"),key=lambda c:rates[c][0]/counts[c])
        counts[c]+=6
    while projected(1)<100:
        c=max(counts,key=lambda c:weight(c)*rates[c][1]/counts[c])
        counts[c]+=6
    rows=[]
    raw_sizes=[]
    for split in ("pilot","modelcal"):
        for dest in sorted((STATE/split).glob("*/group.json")):
            group={k:v["score"] for k,v in read_json(dest)["arms"].items()}
            view=decode(read_json(dest.parent/"Qold.intent.json")["request"])
            choice=decide(features(view,cfg["exponent"],cfg["cv_weight"]),"Rold",cfg)
            group["Rold"]={**group["Rold"],"p":choice["p_under"],"verdict":choice["verdict"]}
            rows.append(group)
            if split=="pilot":
                raw_sizes.append(sum(p.stat().st_size for p in dest.parent.glob("*.json")))
    assert len(rows)==81
    calls=[r for group in rows for a,r in group.items() if a.startswith("Q")]
    sub=[g for g in rows if g["A"]["budget_split"]]
    discord=sum((g["Qold"]["model"]=="mismatch")!=(g["Qextra"]["model"]=="mismatch") for g in sub)
    upper=float(beta.ppf(.8,discord+.5,len(sub)-discord+.5))
    def rankloss(r):
        if not r["valid"]:
            return True
        return not r["sufficient"] or (r["p"]>=.5)!=r["true_under"]
    riskdis=[]
    for g in rows:
        riskdis.append(rankloss(g["Qold"])!=rankloss(g["Rold"]))
    prob=float(beta.ppf(.8,sum(riskdis)+.5,len(riskdis)-sum(riskdis)+.5))
    z=2.24140273
    def eff(j):
        mass=sum(weight(c)*rates[c][j] for c in counts)
        den=sum(weight(c)**2*rates[c][j]/counts[c] for c in counts)
        return mass**2/den
    # Estimate the influence of ranking separately in each arm at the frozen coverage.
    losses=[]
    for a in ("Qold","Rold"):
        ordered=sorted(range(len(rows)),key=lambda i:(-max(rows[i][a]["p"],1-rows[i][a]["p"]) if rows[i][a]["valid"] else 2,rows[i][a]["group"]))
        selected=set(ordered[:math.ceil(len(rows)*.5)])
        losses.append([int(i in selected and rankloss(g[a])) for i,g in enumerate(rows)])
    pilot_risk_sd=float(np.std((np.array(losses[0])-losses[1])/.5,ddof=1))
    nmain=sum(counts.values())
    nstress=6*len(STRESS)
    secs=np.mean([r["model_seconds"] for r in calls])
    main_eff=1/sum(weight(c)**2/counts[c] for c in counts)
    table=[{"cell":"/".join(c),"target_weight":weight(c),"allocated":counts[c],"dev_rate_detectable":rates[c][0],
            "dev_rate_insufficient":rates[c][1]} for c in counts]
    csv_publish(OUT/"design/allocation.csv",table)
    op={}
    operations=[]
    wc=masses(cal)
    for name,arm in (("single","Rsingle"),("old","Rold"),("extra","Rextra")):
        decisions=[decide(get(r,name,cfg),arm,cfg) for r in cal]
        for event,den in (("single_false_alarm",[not r["injected"] for r in cal]),
                          ("budget_split_recall",[r["budget_split"] for r in cal])):
            flags=[x and d["model"]=="mismatch" for x,d in zip(den,decisions)]
            operations.append({"arm":arm,"event":event,"k":sum(flags),"n":sum(den),
                               "rate":sum(flags)/sum(den),"weighted":float(wc@flags/(wc@den))})
    for a in ("Qold","Qextra"):
        # Only the independent model calibration phase sets the applicability guard check.
        singles=[read_json(p)["arms"][a]["score"] for p in sorted((STATE/"modelcal").glob("*/group.json"))]
        neg=[r for r in singles if not r["injected"]]
        op[a]=[sum(r["model"]=="mismatch" for r in neg),len(neg)]
        for event,subset in (("single_false_alarm",neg),("budget_split_recall",[r for r in singles if r["budget_split"]])):
            k=sum(r["model"]=="mismatch" for r in subset)
            operations.append({"arm":a,"event":event,"k":k,"n":len(subset),"rate":k/len(subset),
                               "weighted":None})
    csv_publish(OUT/"design/operating-points.csv",operations)
    plan={"counts":{"/".join(c):n for c,n in counts.items()},"rule":cfg,"development_groups":len(dev),
          "calibration_groups":len(cal),"real_pilot_groups":21,"model_calibration_groups":60,"model_calibration_fpr":op,
          "visible_validation":{"compared":len(validated),"threshold_disagreements":crossed,
             "max_distance_delta":max(abs(r["alternate_visible_distance"]-r["visible_model_distance"]) for r in validated),
             "accepted":len(validated)>=24 and crossed==0},
          "main":nmain,"stress":nstress,"stability":21,"groups":nmain+nstress,
          "expected_detectable":projected(0),"expected_insufficient":projected(1),"effective_detectable":eff(0),
          "effective_insufficient":eff(1),"real_call_seconds":float(secs),"expected_requests":4*(nmain+nstress)+8*21,
          "expected_inference_hours":(4*(nmain+nstress)+8*21)*secs/3600,
          "recall_discordant":[discord,len(sub)],"expected_recall_halfwidth":z*math.sqrt(upper/eff(0)),
          "expected_fixed_risk_halfwidth":z*pilot_risk_sd/math.sqrt(main_eff),
          "risk_discordant_proxy":[sum(riskdis),len(riskdis)],"expected_risk_halfwidth_proxy":z*math.sqrt(prob/(main_eff*.5)),
          "pilot_mean_group_bytes":float(np.mean(raw_sizes)),"pilot_mean_fit_selection_s":float(np.mean([r["fit_and_selection_s"] for r in dev])),
          "pilot_mean_cv_s":float(np.mean([r["cv_s"] for r in dev])),
          "expected_raw_gib":float(np.mean(raw_sizes))*(nmain+nstress+42)/1024**3,
          "desired_halfwidth":{"risk":.10,"recall":.15},"hours_resource_envelope":4.5,"disk_budget_gib":1.5,"fpr_limit":.05,"coverage":.5}
    write_json(OUT/"design/plan.json",plan)
    return plan


if __name__=="__main__":
    import sys
    if "--data" in sys.argv:
        print([len(v) for v in design_data()])
    else:
        print(make())
