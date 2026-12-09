"""Frozen weighted estimands. Re-use the same resampled independent groups in every paired contrast."""
from collections import Counter,defaultdict
import math
import numpy as np
from scipy.stats import beta
from benchmarks.microring_v03.settings import weight
from evaluations.microring_qwen.statistics import cp
from .common import ARMS,QARMS,OUT,HERE,csv_publish,write_json,read_json,json_digest

DRAWS=4000
PAIRS=(("Qold","Min"),("Qold","Rold"),("Qsingle","Rsingle"),("Qextra","Rextra"),("Qecho","Recho"),
       ("Qextra","Qold"),("Rextra","Rold"),("Qextra","Qecho"),("Qextra","Qsingle"),("A","Qextra"))
METRICS={
 "legal":("all",lambda r:r["valid"]),"invalid":("all",lambda r:not r["valid"]),
 "joint":("eligible",lambda r:r["joint"]),"unique_on_solvable":("eligible",lambda r:r["unique"]),
 "correct_coverage":("sufficient",lambda r:r["correct_branch"]),"supported_abstain":("sufficient",lambda r:r["dual"]),
 "supported_wrong":("sufficient",lambda r:r["wrong_with_evidence"]),
 "unsupported_unique":("insufficient",lambda r:r["unsupported_unique"]),
 "keep_both":("insufficient",lambda r:r["correct_dual"]),"budget_split_recall":("budget_split",lambda r:r["model"]=="mismatch"),
 "visible_split_recall":("visible_in_budget",lambda r:r["model"]=="mismatch"),
 "outside_visible_recall":("not_visible_in_budget",lambda r:r["model"]=="mismatch"),
 "new_visible_recall":("visible_split",lambda r:r["model"]=="mismatch"),
 "single_fpr":("single",lambda r:r["model"]=="mismatch"),"single_recall":("single",lambda r:r["model"]=="single_sufficient"),
 "single_pending":("single",lambda r:r["model"]=="undetermined"),"budget_split_pending":("budget_split",lambda r:r["model"]=="undetermined"),
 "boundary_pending":("boundary",lambda r:r["model"]=="undetermined"),"model_pending":("all",lambda r:r["model"]=="undetermined"),
 "model_alarm":("all",lambda r:r["model"]=="mismatch"),"visible_test_available":("all",lambda r:r["cv_evaluable"]),
 "correct_branch_but_missed_split":("correct_in_split",lambda r:r["model"]!="mismatch"),
 "native_unique":("all",lambda r:r["unique"]),"native_risk_when_unique":("unique",lambda r:not r["sufficient"] or not r["correct_branch"]),
 "field_pass":("all",lambda r:r["valid"] and r["prediction"])}
MEANS={"brier":lambda r:r["brier"] if r["valid"] else 1.,"field_rmse":lambda r:r["rmse"] if r["valid"] else 2.,
       "cost":lambda r:r["cost"],"model_seconds":lambda r:r["model_seconds"],
       "fit_selection_seconds":lambda r:r["fit_and_selection_s"],"visible_cv_seconds":lambda r:r["cv_s"]}


def included(r,name):
    if name=="all":return True
    if name=="insufficient":return not r["sufficient"]
    if name=="single":return not r["injected"]
    if name=="boundary":return r["injected"] and not r["budget_split"]
    if name=="visible_in_budget":return r["budget_split"] and r["visible_split"]
    if name=="not_visible_in_budget":return r["budget_split"] and not r["visible_split"]
    if name=="correct_in_split":return r["budget_split"] and r["correct_branch"]
    return bool(r[name])


def divide(a,b):
    a,b=np.broadcast_arrays(a,b)
    return np.divide(a,b,out=np.full(a.shape,np.nan),where=b>0)


def interval(v,alpha=.05):
    good=v[1:][np.isfinite(v[1:])]
    ci=np.quantile(good,[alpha/2,1-alpha/2]) if len(good) else (None,None)
    return dict(weighted=float(v[0]) if np.isfinite(v[0]) else None,lo=ci[0],hi=ci[1],draws=len(good))


class Panel:
    def __init__(self,records,panel,stability=False):
        groups=defaultdict(dict)
        for r in records:
            if r["panel"]==panel:
                groups[r["group"]][r["arm"]]=r
        self.keys=sorted(k for k,v in groups.items() if not stability or "Qold_swap" in v)
        self.groups=[groups[k] for k in self.keys]
        self.n=len(self.keys)
        by=defaultdict(list)
        for i,g in enumerate(self.groups):
            r=g["A"]
            by[r["stress"] if panel=="stress" else r["cell"]].append(i)
        self.w=np.zeros((DRAWS+1,self.n))
        rng=np.random.default_rng(711036)
        block_weights={c:1/len(by) if panel=="stress" else weight(tuple(c.split("/"))) for c in by}
        if stability:
            # One per fine cell; coarsen only the uncertainty blocks, preserving target masses.
            coarse=defaultdict(list);masses=Counter()
            for c,ix in sorted(by.items()):
                coarse[c.split("/")[0]].extend(ix);masses[c.split("/")[0]]+=block_weights[c]
            by,block_weights=coarse,masses
        for c,ix in sorted(by.items()):
            n=len(ix);unit=block_weights[c]/n
            self.w[0,ix]=unit
            self.w[1:,ix]=rng.multinomial(n,np.full(n,1/n),size=DRAWS)*unit
        if not np.allclose(self.w.sum(axis=1),1):
            raise ValueError("incomplete strata")
        self.cache={}

    def arr(self,a,fn):
        return np.array([fn(g[a]) for g in self.groups],float)

    def ratio(self,x,d):
        return divide(self.w@x,self.w@d)

    def rate(self,x,d):
        k=int(sum(x));n=int(sum(d))
        lo,hi=cp(k,n)
        return {"k":k,"n":n,"natural":k/n if n else None,"exact_lo":lo,"exact_hi":hi,**interval(self.ratio(x,d))}

    def metric(self,a,name):
        if (a,name) not in self.cache:
            den,fn=METRICS[name]
            d=self.arr(a,lambda r:included(r,den))
            x=d*self.arr(a,fn)
            self.cache[a,name]=(self.rate(x,d),self.ratio(x,d))
        return self.cache[a,name]

    def risk(self,a,cov):
        conf=self.arr(a,lambda r:max(r["p"],1-r["p"]) if r["valid"] else -1)
        rank=np.lexsort((self.keys,-conf))
        loss=self.arr(a,lambda r:not r["valid"] or not r["sufficient"] or (r["p"]>=.5)!=r["true_under"])[rank]
        w=self.w[:,rank]
        take=np.minimum(w,np.maximum(0,cov-(w.cumsum(axis=1)-w)))
        v=take@loss/cov
        n=math.ceil(cov*len(rank));k=int(loss[:n].sum())
        lo,hi=cp(k,n)
        mass=dict(zip([self.keys[i] for i in rank],take[0]))
        return ({"k":k,"n":n,"natural":k/n,"exact_lo":lo,"exact_hi":hi,**interval(v)},v,mass)


def contingency(panel,a,b,condition,outcome):
    den=panel.arr(a,lambda r:included(r,condition))
    x=panel.arr(a,outcome);y=panel.arr(b,outcome)
    bins=[int(sum(den*(x==u)*(y==v))) for u,v in ((1,1),(1,0),(0,1),(0,0))]
    diff=panel.ratio(den*(x-y),den)
    n=int(sum(den));eq=panel.rate(den*(x==y),den)
    return {"both":bins[0],"left_only":bins[1],"right_only":bins[2],"neither":bins[3],"n":n,
            "natural_difference":(bins[1]-bins[2])/n if n else None,**interval(diff),
            "agreement_k":eq["k"],"agreement_natural":eq["natural"],"agreement_weighted":eq["weighted"],
            "agreement_lo":eq["lo"],"agreement_hi":eq["hi"]}


def branch_class(r):
    if not r["valid"]:return "invalid"
    if r["dual"]:return "dual"
    return "correct_unique" if r["correct_branch"] else "wrong_unique"


def applicability(r):
    if not r["valid"]:return "invalid"
    if r["injected"] and not r["budget_split"]:return "boundary"
    if r["model"]=="undetermined":return "pending"
    return "correct" if r["model"]==("mismatch" if r["budget_split"] else "single_sufficient") else "wrong"


def summary(records,out):
    rates=[];matched=[];outcome_rates=[];curves=[];confusion=[];cross=[];grouped=[];tests=[];stability=[]
    for label in ("main","stress"):
        p=Panel(records,label)
        rankings={}
        risks={}
        for a in ARMS:
            for m in METRICS:
                rates.append({"panel":label,"arm":a,"metric":m,**p.metric(a,m)[0]})
            single,sv=p.metric(a,"single_recall");split,dv=p.metric(a,"budget_split_recall")
            rates.append(dict(panel=label,arm=a,metric="class_balanced_recall",k=None,n=None,
                         components=f'{single["k"]}/{single["n"]} + {split["k"]}/{split["n"]}',
                         natural=(single["natural"]+split["natural"])/2 if single["n"] and split["n"] else None,**interval((sv+dv)/2)))
            for name,fn in MEANS.items():
                x=p.arr(a,fn)
                rates.append(dict(panel=label,arm=a,metric=name,k=None,n=p.n,natural=float(x.mean()),**interval(p.w@x)))
            for cov in (.25,.5,.75,1.):
                risk,v,mass=p.risk(a,cov)
                curves.append(dict(panel=label,arm=a,coverage=cov,**risk))
                if cov==.5:
                    risks[a]=v;rankings[a]=mass
            for condition in ("single","budget_split","visible_in_budget","not_visible_in_budget","boundary"):
                den=p.arr(a,lambda r:included(r,condition))
                for category in ("single_sufficient","mismatch","undetermined","invalid"):
                    x=p.arr(a,lambda r:(r["model"] if r["valid"] else "invalid")==category)
                    confusion.append(dict(panel=label,arm=a,truth_class=condition,submission=category,**p.rate(x*den,den)))
            for sufficient in (False,True):
                den=p.arr(a,lambda r:r["sufficient"]==sufficient)
                for bc in ("correct_unique","wrong_unique","dual","invalid"):
                    for mc in ("correct","wrong","pending","boundary","invalid"):
                        x=p.arr(a,lambda r:branch_class(r)==bc and applicability(r)==mc)
                        cross.append(dict(panel=label,arm=a,sufficient=sufficient,branch=bc,model=mc,**p.rate(den*x,den)))
        for a,b in PAIRS:
            for name,condition,fn in (("joint","eligible",lambda r:r["joint"]),("dual_preserved","insufficient",lambda r:r["correct_dual"]),
                                      ("split_found","budget_split",lambda r:r["model"]=="mismatch"),
                                      ("vis_split_found","visible_in_budget",lambda r:r["model"]=="mismatch")):
                matched.append(dict(panel=label,left=a,right=b,metric=name,**contingency(p,a,b,condition,fn)))
            eq=np.array([g[a]["verdict"]==g[b]["verdict"] and g[a]["valid"] and g[b]["valid"] for g in p.groups],float)
            matched.append(dict(panel=label,left=a,right=b,metric="same_native_branch",**p.rate(eq,np.ones(p.n))))
            for name,cond,flag in (("joint","eligible","joint"),("dual","insufficient","correct_dual"),("split","budget_split","alarm")):
                den=p.arr(a,lambda r:included(r,cond))
                get=lambda r:r["model"]=="mismatch" if flag=="alarm" else r[flag]
                xx=p.arr(a,get);yy=p.arr(b,get)
                for x,y,note in ((1,1,"both"),(1,0,"left_only"),(0,1,"right_only"),(0,0,"neither")):
                    outcome_rates.append(dict(panel=label,left=a,right=b,metric=name,category=note,**p.rate(den*(xx==x)*(yy==y),den)))
            d=risks[a]-risks[b]
            tests.append(dict(panel=label,comparison=a+"-"+b,metric="fixed_risk_difference",**interval(d,.025)))
            for k,g in zip(p.keys,p.groups):
                l,r=g[a],g[b]
                grouped.append(dict(panel=label,group=k,cell=l["cell"],left=a,right=b,eligible=l["eligible"],sufficient=l["sufficient"],
                    budget_split=l["budget_split"],visible_split=l["visible_split"],left_verdict=l["verdict"],right_verdict=r["verdict"],
                    left_model=l["model"],right_model=r["model"],left_joint=l["joint"],right_joint=r["joint"],
                    left_weight_at_half=rankings[a][k],right_weight_at_half=rankings[b][k],
                    joint_delta=int(l["joint"])-int(r["joint"]),brier_delta=(l["brier"] if l["valid"] else 1)-(r["brier"] if r["valid"] else 1),
                    rmse_delta=(l["rmse"] if l["valid"] else 2)-(r["rmse"] if r["valid"] else 2),
                    left_only_joint=bool(l["joint"] and not r["joint"]),right_only_joint=bool(r["joint"] and not l["joint"])))
        for b in ("Qold","Qecho","Qsingle","Rextra"):
            diff=p.metric("Qextra","budget_split_recall")[1]-p.metric(b,"budget_split_recall")[1]
            tests.append(dict(panel=label,comparison="Qextra-"+b,metric="recall_difference",**interval(diff,.025)))
        for a in ("Qold","Qextra","Qecho","Rold","Rextra","Qsingle","Rsingle"):
            row,dist=p.metric(a,"single_fpr")
            k,n=row["k"],row["n"]
            upper=max(float(np.quantile(dist[1:],.95)),float(beta.ppf(.95,k+1,n-k)) if k<n else 1.)
            tests.append(dict(panel=label,comparison=a,metric="single_fpr_guard",guard_upper=upper,
                              passes=upper<=.05 and row["natural"]<=.05,**row))
    s=Panel(records,"main",True)
    for a in QARMS:
        for variant in ("swap","repeat"):
            b=a+"_"+variant
            for key in ("verdict","model","joint","valid","p"):
                changed=np.array([g[a][key]!=g[b][key] for g in s.groups],float)
                den=s.arr(a,lambda r:r["eligible"]) if key=="joint" else np.ones(s.n)
                stability.append(dict(arm=a,variation=variant,field=key,**s.rate(den*changed,den)))
    release=sorted(records,key=lambda r:(r["group"],r["arm"]))
    for file,rows in (("performance",rates),("matched",matched),("matched-classes",outcome_rates),("risk-coverage",curves),("model-confusion",confusion),
                      ("evidence-branch-applicability",cross),("paired-groups",grouped),("comparisons",tests),("stability",stability)):
        csv_publish(out/(file+".csv"),rows)
    csv_publish(out/"groups.csv",[{k:r[k] for k in sorted(r)} for r in release])
    write_json(out/"protocol-failures.json",[{"group":r["group"],"arm":r["arm"],"error":r["error"]} for r in release if not r["valid"]])
    a=[r for r in release if r["arm"]=="A"]
    totals={p:{m:sum(included(r,m) for r in a if r["panel"]==p) for m in ("all","eligible","sufficient","insufficient","single","budget_split","visible_in_budget","boundary")} for p in ("main","stress")}
    main=[r for r in tests if r["panel"]=="main"]
    find=lambda c,m:next(r for r in main if r["comparison"]==c and r["metric"]==m)
    risk=find("Qold-Rold","fixed_risk_difference")
    rec=find("Qextra-Qold","recall_difference")
    pl=find("Qextra-Qecho","recall_difference")
    cap=find("Qextra","single_fpr_guard")
    result={"groups":len(a),"sessions":len(release),"calls":sum(r["arm"].startswith("Q") for r in release),"totals":totals,
            "score_sha256":json_digest(release),"valid":sum(r["valid"] for r in release),"primary_risk":bool(risk["hi"]<0),
            "primary_recall_with_guard":bool(rec["lo"]>0 and cap["passes"]),
            "incremental_numeric_content_with_guard":bool(rec["lo"]>0 and pl["lo"]>0 and cap["passes"])}
    write_json(out/"manifest.json",result)
    return result
