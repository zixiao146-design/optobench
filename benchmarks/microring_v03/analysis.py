"""Stratified, paired group estimates and descriptive identifiability audits."""
from collections import Counter,defaultdict
import numpy as np
from scipy.stats import beta
from benchmarks.microring_v02.common import json_digest,write_json
from benchmarks.microring_v02.report import csv_publish
from benchmarks.microring_v02.runner import write_gzip
from .matrix import selection
from .settings import BUDGETS,METHODS,OUT,weight,strata


def interval(k,n):
    if not n:
        return [None,None]
    return [float(beta.ppf(.025,k,n-k+1)) if k else 0.,
            float(beta.ppf(.975,k+1,n-k)) if k<n else 1.]


def rates(rows):
    can=[r for r in rows if r["opening_capable"]]
    seen=[r for r in rows if not r["observed_capable"]]
    no=[r for r in rows if not r["opening_capable"]]
    split=[r for r in rows if r["detectable_split"]]
    single=[r for r in rows if not r["split_injected"]]
    return dict(groups=len({r["group"] for r in rows}),cases=len(rows),capable=len(can),
                capable_correct=sum(r["branch_correct"] for r in can),capable_abstain=sum(r["abstained"] for r in can),
                joint=sum(r["joint_success"] for r in can),opening_incapable=len(no),
                opening_unique=sum(not r["abstained"] for r in no),actual_incapable=len(seen),
                actual_unique=sum(not r["abstained"] for r in seen),
                detectable=len(split),split_recall=sum(r["failure_model_call"] for r in split),
                single=len(single),single_fp=sum(r["failure_model_call"] for r in single),
                brier=np.mean([r["brier"] for r in rows]),cost=np.mean([r["cost"] for r in rows]),
                field_rmse=np.mean([r["field_rmse"] for r in rows]))


def paired(items):
    by_case={(r["case"],r["budget"],r["method"]):r for r in items}
    groups=defaultdict(list)
    for r in items:
        groups[r["cell"],r["group"],r["budget"],r["method"]].append(r)
    rng=np.random.default_rng(303149)
    draws=4000
    boots={}
    for c in strata():
        n=sum(k[0]==c and k[2:]==(0,"eig") for k in groups)
        boots[c]=rng.integers(0,n,(draws,n))
    public=[]
    comparisons=[]
    attr=[]
    matrix=[]
    for b in BUDGETS:
        for method in METHODS:
            base=np.zeros(3)
            for c in strata():
                g=[v for (cell,_,budget,m),v in groups.items() if (cell,budget,m)==(c,b,method)]
                base+=weight(c)*np.mean([[np.mean([r[k] for r in v]) for k in ("field_rmse","cost","brier")] for v in g],axis=0)
            matrix.append(dict(budget=b,method=method,rmse=base[0],cost=base[1],brier=base[2]))
        for left,right in (("eig","fixed"),("eig","cheap"),("eig","opening"),("opening","fixed"),("opening","opening_preset"),("opening_preset","preset"),
                           ("fixed","preset"),("cheap","cheap_preset"),("eig","menu"),("eig","expert")):
            estimates=np.zeros((draws,2))
            mean=np.zeros(2)
            for cell in strata():
                vector=[]
                for (c,gid,bb,m),v in groups.items():
                    if (c,bb,m)!=(cell,b,left):
                        continue
                    matched=[by_case[r["case"],b,right] for r in v]
                    delta=np.mean([[r[key]-s[key] for key in ("field_rmse","cost")]
                                   for r,s in zip(v,matched,strict=True)],axis=0)
                    vector.append((gid,delta))
                    public.append(dict(group=gid,budget=b,method=left,control=right,rmse=float(delta[0]),cost=float(delta[1])))
                arr=np.array([v for _,v in sorted(vector,key=lambda el:el[0])])
                estimates+=weight(cell)*arr[boots[cell]].mean(axis=1)
                mean+=weight(cell)*arr.mean(axis=0)
            for j,k in enumerate(("field_rmse","cost")):
                lo,hi=np.quantile(estimates[:,j],[.025,.975])
                simlo,simhi=np.quantile(estimates[:,j],[.0125,.9875])
                comparisons.append(dict(budget=b,method=left,control=right,metric=k,delta=mean[j],lo95=lo,hi95=hi,
                                        lo975=simlo,hi975=simhi,groups=sum(a.shape[1] for a in boots.values())))
        both=set()
        changed=set()
        actual=set()
        extended=set()
        feasible=set()
        diff=defaultdict(list)
        for r in items:
            if r["method"]!="eig" or r["budget"]!=b:
                continue
            g=r["group"]
            if b>=2:  # power_detail plus reference are available on all simulation rigs
                feasible.add(g)
            a=r["actions"]
            other=by_case[r["case"],b,"opening"]
            o=other["actions"]
            if len(a)>=2:
                actual.add(g)
            if len(a)>=2 and len(o)>=2 and a[0]==o[0]:
                both.add(g)
                if a[1]!=o[1]:
                    changed.add(g)
                    diff[g].append(r["field_rmse"]-other["field_rmse"])
            if (len(a)>=2)!=(len(o)>=2):
                extended.add(g)
        attr.append(dict(budget=b,can_afford_two=len(feasible),eig_executed_two=len(actual),both_executed_two=len(both),
                         changed_second_purchase=len(changed),one_path_stopped=len(extended),
                         changed_group_rmse=float(np.mean([np.mean(v) for v in diff.values()])) if diff else None))
    return comparisons,public,attr,matrix


def reference_audit(probes):
    groups=defaultdict(dict)
    false_groups=set()
    false_joint=set()
    for r in probes:
        if not r["observed_capable"] and not r["abstained"]:
            if r["method"]=="probe:reference":
                false_groups.add(r["group"])
            if r["method"]=="probe:phase_near,reference":
                false_joint.add(r["group"])
        groups[r["group"]].setdefault(r["method"][6:],r)
    result=[]
    for cell in (c for c in strata() if c[0]=="S3"):
        part=[v for v in groups.values() if v[""]["cell"]==cell]
        for b in BUDGETS:
            cats=Counter()
            negative=0
            joint_false=joint_negative=0
            for v in part:
                near=v["phase_near"]["observed_capable"] and b>=2
                joint=v["phase_near,reference"]["observed_capable"] and b>=3
                any_cap=any(r["observed_capable"] for r in v.values() if r["cost"]<=b)
                cat="near_enough" if near else "joint_needed" if joint else "other_action" if any_cap else "incapable"
                cats[cat]+=1
                group=v[""]["group"]
                negative+=group in false_groups
                joint_negative+=not v["phase_near,reference"]["observed_capable"]
                joint_false+=group in false_joint
                u=v["phase_near,reference"]
                rev=v["reference,phase_near"]
                assert (u["p_under"],u["field_rmse"])==(rev["p_under"],rev["field_rmse"])
            result.append(dict(level=cell[1],mode=cell[2],budget=b,n=len(part),
                               **{k:cats[k] for k in ("near_enough","joint_needed","other_action","incapable")},
                               ref_only_unique=negative,ref_only_group_n=len(part),
                               ref_only_zero_upper95=interval(negative,len(part))[1],
                               joint_incapable=joint_negative,joint_incapable_unique=joint_false,
                               joint_incapable_upper95=interval(joint_false,joint_negative)[1]))
    return result


def terminal_audit(allrows):
    rows=[r for r in allrows if r["method"]=="eig" and r["budget"]==4]
    tables=[]
    curve=[]
    matched=[]
    for label,subset in (("all",rows),("S2-high",[r for r in rows if r["cell"][:2]==("S2","high")])):
        sizes=Counter(r["group"] for r in subset)
        nc=Counter({c:len({r["group"] for r in subset if r["cell"]==c}) for c in {r["cell"] for r in subset}})
        w=np.array([weight(r["cell"])/nc[r["cell"]]/sizes[r["group"]] for r in subset])
        w/=w.sum()
        y=np.array([r["true_under"] for r in subset])
        can=np.array([r["opening_capable"] for r in subset])
        seen=np.array([r["observed_capable"] for r in subset])
        actual_coverage=None
        for method,p,v in (("new","p_under","verdict"),("legacy","old_p","old_verdict"),("always_dual",None,None)):
            prob=np.array([r[p] if p else .5 for r in subset])
            single=np.array([r[v]!="undetermined" if v else False for r in subset])
            correct=(prob>.5)==y
            supported=seen&correct
            conf=np.maximum(prob,1-prob)
            cov=float(w@single)
            if actual_coverage is None:
                actual_coverage=cov
            def rate(mask,value):
                return float(w@(mask*value)/(w@mask)) if w@mask else None
            tables.append(dict(subset=label,rule=method,cases=len(subset),groups=len(sizes),
                               opening_incapable=int(sum(~can)),opening_unique=int(sum(~can&single)),
                               actual_incapable=int(sum(~seen)),actual_unique=int(sum(~seen&single)),
                               capable=int(sum(can)),correct_unique=int(sum(can&single&correct)),abstained=int(sum(can&~single)),
                               capable_coverage=rate(can,single),capable_correct=rate(can,single*correct),
                               capable_abstention=rate(can,~single),actual_unique_rate=rate(~seen,single),
                               brier=float(w@(prob-y.astype(float))**2),coverage=cov))
            if method=="always_dual":
                curve.append(dict(subset=label,rule=method,coverage=0.,risk=None))
                continue
            rank=np.argsort(-conf,kind="stable")
            def at(target):
                if target<=0:
                    return None
                score=conf[rank[min(len(rank)-1,np.searchsorted(np.cumsum(w[rank]),target))]]
                higher=conf>score
                ties=conf==score
                fraction=np.clip((target-w@higher)/(w@ties),0,1)
                return float((w@(higher*(~supported))+fraction*(w@(ties*(~supported))))/target)
            for cov_target in np.linspace(0,1,51):
                curve.append(dict(subset=label,rule=method,coverage=cov_target,risk=at(cov_target)))
            matched.append(dict(subset=label,rule=method,coverage=actual_coverage,risk=at(actual_coverage)))
    return tables,curve,matched


def publish(rows,split):
    out=OUT/split
    items=[r for r in rows if r["method"] in METHODS]
    probes=[r for r in rows if r["method"].startswith("probe:")]
    comp,diffs,attr,matrix=paired(items)
    csv_publish(out/"paired.csv",comp)
    write_gzip(out/"group-differences.jsonl.gz",diffs)
    csv_publish(out/"matrix.csv",matrix)
    csv_publish(out/"attribution.csv",attr)
    csv_publish(out/"reference.csv",reference_audit(probes))
    cells=defaultdict(list)
    for r in rows:
        cells[r["cell"],r["budget"],r["method"]].append(r)
    csv_publish(out/"cells.csv",[dict(mechanism=c[0],difficulty=c[1],instrument=c[2],budget=b,method=m,**rates(v))
                                 for (c,b,m),v in sorted(cells.items())])
    from .terminal_stats import terminal_effects
    csv_publish(out/"terminal-paired.csv",terminal_effects(items))
    old_rows=[]
    for (c,b,m),v in sorted(cells.items()):
        if m not in METHODS:
            continue
        legacy=[]
        for r in v:
            p=r["old_p"]
            real="under" if r["true_under"] else "over"
            correct=r["old_verdict"]==real
            legacy.append({**r,"p_under":p,"abstained":r["old_verdict"]=="undetermined",
                           "branch_correct":correct,"brier":(p-r["true_under"])**2,
                           "joint_success":r["opening_capable"] and correct and r["prediction_pass"]})
        old_rows.append(dict(mechanism=c[0],difficulty=c[1],instrument=c[2],budget=b,method=m,**rates(legacy)))
    csv_publish(out/"legacy-terminal-same-path.csv",old_rows)
    terminal,curve,matched=terminal_audit(items)
    csv_publish(out/"terminal.csv",terminal)
    csv_publish(out/"risk-coverage.csv",curve)
    csv_publish(out/"matched-coverage.csv",matched)
    gold=[r for r in items if r["method"]=="expert" and r["budget"] in (2,4) and r["gold_gate"] and r["opening_capable"]]
    strict=[r for r in items if r["method"]=="expert" and r["strict"]]
    single=[r for r in items if r["method"]=="expert" and r["mechanism"]=="S1"]
    nstrict=len({r["group"] for r in strict})
    kstrict=len({r["group"] for r in strict if not r["abstained"]})
    m=dict(groups=len({r["group"] for r in rows}),devices=len({r["case"] for r in rows}),sessions=len(rows),
           matrix_sessions=len(items),probe_sessions=len(probes),gold=[sum(r["joint_success"] for r in gold),len(gold)],
           strict=[sum(not r["abstained"] for r in strict),len(strict)],strict_group_interval=interval(kstrict,nstrict),
           strict_groups=nstrict,single_model_fp=[sum(r["failure_model_call"] for r in single),len(single)],
           score_digest=json_digest([[r["case"],r["method"],r["budget"],r["field_rmse"],r["cost"],r["p_under"],
                                      r["old_p"],r["verdict"],r["model_verdict"],r["joint_success"]] for r in rows]))
    write_json(out/"manifest.json",m)
    return m
