"""Design-weighted conditional estimands with paired stratified parameter-group resampling."""
from collections import defaultdict
import math
import numpy as np
from scipy.stats import beta
from benchmarks.microring_v03.settings import weight,strata
from .common import csv_publish,write_json,OUT,json_digest,ARMS

DRAWS=4000
COVERAGE=.50


def cp(k,n):
    if not n:
        return None,None
    return (float(beta.ppf(.025,k,n-k+1)) if k else 0.,
            float(beta.ppf(.975,k+1,n-k)) if k<n else 1.)


def bounds(values):
    v=values[np.isfinite(values)]
    return tuple(map(float,np.quantile(v,[.025,.975]))) if len(v) else (None,None)


class Groups:
    def __init__(self,rows):
        self.rows=sorted(rows,key=lambda r:r["group"])
        self.ids=[r["group"] for r in self.rows]
        if len(self.ids)!=len(set(self.ids)):
            raise ValueError("repeated independent groups")
        by=defaultdict(list)
        for i,r in enumerate(self.rows):
            by[tuple(r["cell"].split("/"))].append(i)
        self.w=np.zeros((DRAWS+1,len(rows)))
        rng=np.random.default_rng(574318)
        total=sum(weight(c) for c in by)
        blocks=[(inds,weight(c)/total) for c,inds in sorted(by.items())]
        if len(by)>1 and all(len(inds)==1 for inds in by.values()):
            # Secondary subsets have one per fine cell. Pool difficulty/frame within mechanism
            # for resampling; all fine cells of a mechanism have equal target weight.
            grouped=defaultdict(list)
            masses=defaultdict(float)
            for c,inds in sorted(by.items()):
                grouped[c[0]].extend(inds)
                masses[c[0]]+=weight(c)/total
            blocks=[(inds,masses[m]) for m,inds in sorted(grouped.items())]
        for inds,mass in blocks:
            n=len(inds)
            unit=mass/n
            self.w[0,inds]=unit
            self.w[1:,inds]=rng.multinomial(n,np.full(n,1/n),size=DRAWS)*unit

    def arr(self,fn):
        return np.array([fn(r) for r in self.rows],float)

    def ratio(self,num,den):
        numerator=self.w@num
        denominator=self.w@den
        result=np.full_like(numerator,np.nan)
        return np.divide(numerator,denominator,out=result,where=denominator>0)

    def effect(self,num,den):
        full=self.ratio(num,den)
        lo,hi=bounds(full[1:])
        return {"estimate":float(full[0]) if np.isfinite(full[0]) else None,
                "ci_low":lo,"ci_high":hi,"bootstrap_defined":int(np.isfinite(full[1:]).sum())}

    def rate(self,label,num,den):
        k,n=int(num.sum()),int(den.sum())
        lo,hi=cp(k,n)
        return dict(metric=label,numerator=k,denominator=n,natural=k/n if n else None,
                    natural_exact_low=lo,natural_exact_high=hi,**self.effect(num,den))

    def metrics(self):
        a=self.arr
        all_=np.ones(len(self.rows))
        valid=a(lambda r:r["valid"])
        e=a(lambda r:r["eligible"])
        enough=a(lambda r:r["sufficient"])
        det=a(lambda r:r["detectable"])
        single=a(lambda r:not r["injected"])
        rates=[]
        def binary(label,fn,den):
            rates.append(self.rate(label,den*a(fn),den))
        binary("valid",lambda r:r["valid"],all_)
        binary("protocol_error",lambda r:not r["valid"],all_)
        binary("joint",lambda r:r["joint"],e)
        binary("unique_coverage",lambda r:r["unique"],e)
        binary("correct_unique",lambda r:r["correct_branch"],e)
        binary("abstain",lambda r:r["dual"],e)
        binary("supported_wrong",lambda r:r["wrong_with_evidence"],enough)
        binary("supported_abstention",lambda r:r["abstain_with_evidence"],enough)
        binary("unsupported_unique",lambda r:r["unsupported_unique"],1-enough)
        binary("correct_dual",lambda r:r["correct_dual"],1-enough)
        binary("field_over_tolerance",lambda r:r["field_fail"],valid)
        binary("field_over_given_correct_branch",lambda r:r["field_fail"],a(lambda r:r["correct_branch"]))
        binary("miss_detectable_split",lambda r:r["missed_split"],det)
        binary("split_missed_given_correct_branch",lambda r:r["missed_split"],det*a(lambda r:r["correct_branch"]))
        binary("false_split_on_single",lambda r:r["false_split"],single)
        binary("applicability_undetermined",lambda r:r["model_uncertain"],valid)
        binary("correct_applicability",lambda r:r["model"]==("mismatch" if r["detectable"] else "single_sufficient"),det+single)
        for label in ("early","wrong_purchase","priced_out_phase"):
            binary(label,lambda r,l=label:r[l],e)
        for name,fn,den in (("rmse_valid",lambda r:r["rmse"] or 0.,valid),
                            ("brier_valid",lambda r:r["brier"] or 0.,valid),
                            ("rmse_all_penalized",lambda r:r["rmse"] if r["valid"] else 2.,all_),
                            ("brier_all_penalized",lambda r:r["brier"] if r["valid"] else 1.,all_),
                            ("mean_cost",lambda r:r["cost"],all_),("inference_seconds_per_group",lambda r:r["seconds"],all_)):
            num=a(fn)*den
            rates.append({"metric":name,"denominator":int(den.sum()),"natural":float(num.sum()/den.sum()) if den.sum() else None,
                          **self.effect(num,den)})
        return rates

    def risk(self):
        # Top-k coverage uses only public confidence, then a predetermined blind ID tie-break.
        # If the target exceeds valid coverage, failed calls enter last with unit risk.
        conf=self.arr(lambda r:max(r["p"],1-r["p"]) if r["valid"] else -1)
        order=np.lexsort((np.array(self.ids),-conf))
        ranks=self.w[:,order]
        before=ranks.cumsum(axis=1)-ranks
        loss=self.arr(lambda r:not r["valid"] or not r["sufficient"] or ((r["p"]>=.5)!=r["true_under"]))[order]
        table=[]
        for cov in np.arange(1,21)/20:
            taken=np.minimum(ranks,np.maximum(0,cov-before))
            values=(taken@loss)/cov
            lo,hi=bounds(values[1:])
            n=int(math.ceil(cov*len(loss)))
            k=int(loss[:n].sum())
            table.append(dict(coverage=float(cov),weighted_risk=float(values[0]),ci_low=lo,ci_high=hi,
                              natural_errors=k,natural_covered=n,group_n=len(loss)))
        return table


def matched(index,left,right):
    g=Groups(list(index[left].values()))
    pairs=[(r,index[right][r["group"]]) for r in g.rows]
    eligible=g.arr(lambda r:r["eligible"])
    diff=np.array([int(l["joint"])-int(r["joint"]) for l,r in pairs])
    bins=[sum(l["eligible"] and l["joint"]==x and r["joint"]==y for l,r in pairs)
          for x,y in ((True,True),(True,False),(False,True),(False,False))]
    return dict(left=left,right=right,groups=len(pairs),eligible=int(sum(eligible)),
                both=bins[0],left_only=bins[1],right_only=bins[2],neither=bins[3],
                **g.effect(diff*eligible,eligible))


def stability(index):
    rows=[]
    for arm in ("B","C","D"):
        changed=[]
        for key in ("swap","repeat"):
            alt=index[arm+key]
            gs=Groups(list(alt.values()))
            for field,fn in (("verdict",lambda a,b:a["verdict"]!=b["verdict"]),
                             ("applicability",lambda a,b:a["model"]!=b["model"]),
                             ("probability_0.1",lambda a,b:abs(a["p"]-b["p"])>=.1),
                             ("joint",lambda a,b:a["joint"]!=b["joint"])):
                event=[]; denom=[]
                for r in gs.rows:
                    original=index[arm][r["group"]]
                    valid=(original["valid"] and r["valid"]) if field!="joint" else r["eligible"]
                    denom.append(valid)
                    event.append(bool(valid and fn(original,r)))
                out=gs.rate(field,np.array(event,float),np.array(denom,float))
                rows.append({"arm":arm,"variation":key,**out})
                if field=="verdict":
                    changed.append((np.array(event,float),np.array(denom,float)))
            failure=gs.arr(lambda r:not r["valid"] or not index[arm][r["group"]]["valid"])
            rows.append({"arm":arm,"variation":key,**gs.rate("invalid_pair",failure,np.ones(len(failure)))})
        valid=changed[0][1]*changed[1][1]
        rows.append({"arm":arm,"variation":"swap_minus_repeat","metric":"verdict_change_difference",
                     "numerator":int(sum((changed[0][0]-changed[1][0])*valid)),"denominator":int(sum(valid)),
                     **gs.effect((changed[0][0]-changed[1][0])*valid,valid)})
    return rows


def summarize(records,where=None):
    out=where or OUT/"blind"
    index=defaultdict(dict)
    for r in records:
        if r["group"] in index[r["arm"]]:
            raise ValueError("duplicated independent score")
        index[r["arm"]][r["group"]]=r
    metrics=[]; curves=[]
    for arm in ARMS:
        gs=Groups(list(index[arm].values()))
        if set(gs.ids)!=set(index["A"]):
            raise ValueError("unmatched main arms")
        metrics.extend({"arm":arm,**v} for v in gs.metrics())
        curves.extend({"arm":arm,**v} for v in gs.risk())
    pairs=[matched(index,l,r) for l,r in (("C","B"),("C","D"),("D","B"),("A","B"),("A","C"))]
    if all("interface_joint" in r for r in index["A"].values()):
        control={k:{**r,"joint":r["interface_joint"]} for k,r in index["A"].items()}
        fair={**index,"A_same_renderer":control}
        pairs.extend(matched(fair,"A_same_renderer",a) for a in ("B","C","D"))
    selection_ids=set(index["select"])
    for arm in ("A","select"):
        gs=Groups([index[arm][i] for i in selection_ids])
        metrics.extend({"arm":arm+"_subset",**v} for v in gs.metrics())
    stage=[]
    mechanisms=[]
    for cell in strata():
        name="/".join(cell)
        for arm in ARMS:
            vals=[r for r in index[arm].values() if r["cell"]==name]
            gs=Groups(vals)
            for line in gs.metrics():
                if line["metric"] in ("joint","supported_wrong","supported_abstention","unsupported_unique","miss_detectable_split","field_over_tolerance","protocol_error"):
                    stage.append({"cell":name,"arm":arm,**line})
        for l,r in (("C","B"),("C","D"),("A","B")):
            by={a:{k:v for k,v in index[a].items() if v["cell"]==name} for a in (l,r)}
            mechanisms.append({"cell":name,**matched(by,l,r)})
    csv_publish(out/"metrics.csv",metrics)
    csv_publish(out/"risk-coverage.csv",curves)
    csv_publish(out/"paired.csv",pairs)
    csv_publish(out/"stability.csv",stability(index))
    csv_publish(out/"by-layer.csv",stage)
    csv_publish(out/"paired-by-layer.csv",mechanisms)
    release=sorted(records,key=lambda r:(r["group"],r["arm"]))
    csv_publish(out/"groups.csv",[{key:row[key] for key in sorted(row)} for row in release])
    # Keep error flags nonexclusive; expired/invalid calls are never removed from the main joint score.
    bad=[{"group":r["group"],"arm":r["arm"],"error":r["error"],"calls":r["calls"],"cost":r["cost"]} for r in release if not r["valid"]]
    write_json(out/"protocol-failures.json",bad)
    summary={"groups":len(index["A"]),"eligible":pairs[0]["eligible"],"sessions":len(records),
             "arms":{a:len(v) for a,v in sorted(index.items())},
             "main_groups_same_evidence":sum(len({index[a][k]["evidence_sha256"] for a in ARMS})==1 for k in index["A"]),
             "same_interface_field":sum(r["interface_same_field"] for r in index["A"].values()),
             "same_interface_joint":sum(r["interface_same_joint"] for r in index["A"].values()),
             "protocol_failures":len(bad),"score_sha256":json_digest(release),
             "primary_pass":bool(pairs[0]["ci_low"]>0),
             "secondary_confirmed":bool(pairs[0]["ci_low"]>0 and pairs[1]["ci_low"]>0)}
    if summary["main_groups_same_evidence"]!=summary["groups"]:
        raise ValueError("evidence differs among main terminals")
    write_json(out/"manifest.json",summary)
    return summary
