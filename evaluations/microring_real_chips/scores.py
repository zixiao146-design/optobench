"""Post-lock scoring. No judge fields enter a participant request."""
import csv
import io
import json
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from scipy.stats import beta
from .acquire import atomic
from .binding import digest

def read(path):return json.loads(path.read_text())

def csv_out(path,rows,columns):
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=columns,extrasaction="ignore",lineterminator="\n")
    writer.writeheader();writer.writerows(rows);path.write_text(out.getvalue())

def error(pred,truth,circular=False):
    actual=np.array(truth,dtype=float);mask=np.isfinite(actual)
    if not mask.any():return None
    d=np.asarray(pred)[mask]-actual[mask]
    if circular:d=np.angle(np.exp(1j*d))
    return float(np.sqrt(np.mean(d*d)))

def chipweights(rows,by_source=False):
    out=np.zeros(len(rows));groups=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for i,r in enumerate(rows):groups[r["src"] if by_source else "*"][r["chip_id"]][r["device_id"]].append(i)
    for chips in groups.values():
        for devices in chips.values():
            for ids in devices.values():out[ids]=1/(len(groups)*len(chips)*len(devices)*len(ids))
    return out

def top_risk(rows,arm,weights):
    if not len(rows):return None
    ranked=[]
    for r,w in zip(rows,weights,strict=True):
        a=r["answers"][arm];p=a["p_under"]
        risk=not a["valid"] or r["sufficiency"] is False or (("under" if p is not None and p>=.5 else "over")!=r["branch_gold"])
        ranked.append((-(max(p,1-p) if a["valid"] else 2),r["id"],float(w),bool(risk)))
    used=0.;loss=0.;pieces=[]
    for _,uid,w,wrong in sorted(ranked):
        take=min(w,.5-used)
        if take<=1e-14:break
        used+=take;loss+=wrong*take;pieces.append((uid,wrong,take))
    return {"risk":loss/used,"used":len(pieces),"wrong_selected":sum(v[1] for v in pieces),"mass":used}

def delta(rows,e,by_source=False):
    if not rows:return None
    weights=chipweights(rows,by_source)
    if e=="E1":return top_risk(rows,"Qold",weights)["risk"]-top_risk(rows,"Rold",weights)["risk"]
    return float(sum(w*(int(r["answers"]["Rextra"]["model"]=="mismatch")-int(r["answers"]["Qextra"]["model"]=="mismatch")) for r,w in zip(rows,weights)))

def compare(rows,e):
    chips=sorted({r["chip_id"] for r in rows});labs={r["lab"] for r in rows}
    out={"windows":len(rows),"chips":len(chips),"labs":len(labs),"chip_equal_delta":delta(rows,e),
         "source_equal_delta":delta(rows,e,True),"leave_source_out":{k:delta([r for r in rows if r["src"]!=k],e) for k in sorted({r["src"] for r in rows})},"interval_97.5":None}
    if len(chips)>=8 and len(labs)>=2 and all(r.get("kind")=="systematic" for r in rows):
        rng=np.random.default_rng(44603);draws=[]
        by={c:[r for r in rows if r["chip_id"]==c] for c in chips}
        for _ in range(10000):
            sample=[{**r,"chip_id":str(i)} for i,c in enumerate(rng.choice(chips,len(chips))) for r in by[c]]
            draws.append(delta(sample,e))
        out["interval_97.5"]=np.quantile(draws,[.0125,.9875]).tolist()
    if e=="E1":out["top_half"]={arm:top_risk(rows,arm,chipweights(rows)) for arm in ("Qold","Rold")}
    else:
        pairs=Counter((r["answers"]["Rextra"]["model"]=="mismatch",r["answers"]["Qextra"]["model"]=="mismatch") for r in rows)
        out["both_rule_only_qwen_only_neither"]=[pairs[a] for a in [(1,1),(1,0),(0,1),(0,0)]]
    return out

def score(bound,runs,out):
    out.mkdir(parents=True,exist_ok=True)
    mapping=read(bound/"map.json");binding=read(bound/"binding.json")
    if digest(mapping)!=binding["mapping"]:raise ValueError("judge map changed")
    rows=[];flat=[];chips=[];flow=[];dis=[]
    for r in mapping:
        uid=r["id"]
        if uid not in binding["inputs"]:continue
        target=read(bound/"judge"/(uid+".json"))
        if digest(target)!=binding["targets"][uid]:raise ValueError("held block changed")
        group=read(runs/uid/"group.json")
        if group["input"]!=binding["inputs"][uid]:raise ValueError("unbound input")
        ans={}
        for arm,a in group["arms"].items():
            answ=a["answer"];v=answ or {}
            values=dict(valid=answ is not None,p_under=v.get("p_under"),verdict=v.get("verdict"),model=v.get("model"),
                power_rmse=error(v["power"],target["power"]) if answ else None,
                relative_phase_rmse=error(v["phase"],target["phase"],True) if answ else None,
                field_rmse=None,error=a["error"],cost=v.get("cost"),fit_failed=a["fit_failed"],
                seconds=a["seconds"],packet_sha256=a["packet_sha256"],array_sha256=digest(v["field"]) if answ else None)
            ans[arm]=values
            flat.append(dict(id=uid,chip_id=r["chip_id"],device_id=r["device_id"],role=r["window_role"],tier=r["kind"],
                             branch_gold=r["branch_gold"],evidence_sufficient=r["sufficiency"],split_gold=r["split_gold"],
                             split_visible=r["split_visible"],arm=arm,**values))
        for q,rarm in [("Qold","Rold"),("Qextra","Rextra")]:
            if ans[q]["packet_sha256"]!=ans[rarm]["packet_sha256"]:raise ValueError("different instruments")
            if (ans[q]["verdict"],ans[q]["model"])!=(ans[rarm]["verdict"],ans[rarm]["model"]):
                dis.append(dict(id=uid,chip_id=r["chip_id"],arms=q+"/"+rarm,q_verdict=ans[q]["verdict"],rule_verdict=ans[rarm]["verdict"],
                                q_model=ans[q]["model"],rule_model=ans[rarm]["model"],gold=r["branch_gold"],split=r["split_gold"]))
        rows.append({**r,"answers":ans})
    if len(rows)!=len(binding["inputs"]):raise ValueError("pair coverage changed")
    for source in sorted({r["src"] for r in mapping}):
        rr=[r for r in mapping if r["src"]==source];accepted=[r for r in rows if r["src"]==source]
        for (role,why),n in sorted(Counter((r["window_role"],r["selection"]) for r in rr).items()):
            flow.append(dict(source=source,role=role,status=why,n=n))
        for chip in sorted({r["chip_id"] for r in accepted}):
            for role in ("fixed_power","visible_relative_phase"):
                subset=[r for r in accepted if r["chip_id"]==chip and r["window_role"]==role]
                if not subset:continue
                for arm in subset[0]["answers"]:
                    aa=[r["answers"][arm] for r in subset]
                    def avg(k):
                        vv=[v[k] for v in aa if v[k] is not None]
                        return float(np.mean(vv)) if vv else None
                    chips.append(dict(source=source,chip_id=chip,role=role,arm=arm,n=len(aa),valid=sum(a["valid"] for a in aa),
                       unique=sum(a["verdict"] in ("over","under") for a in aa),dual=sum(a["verdict"]=="undetermined" for a in aa),
                       alarm=sum(a["model"]=="mismatch" for a in aa),pending=sum(a["model"]=="undetermined" for a in aa),
                       power_rmse=avg("power_rmse"),relative_phase_rmse=avg("relative_phase_rmse"),cost=avg("cost")))
    primary=[r for r in rows if r["window_role"]=="fixed_power" and r["kind"]=="systematic"]
    gold=[r for r in primary if r["branch_gold"] is not None]
    e1=[r for r in primary if r["sufficiency"] is False or r["sufficiency"] is True and r["branch_gold"] is not None]
    e2=[r for r in primary if r["split_gold"]=="natural" and r["split_visible"] is True]
    neg=[r for r in primary if r["independent_negative"]]
    false={}
    for arm in ("Qextra","Rextra"):
        negchips={r["chip_id"] for r in neg};n=len(negchips)
        k=sum(any(r["chip_id"]==c and (not r["answers"][arm]["valid"] or r["answers"][arm]["model"]=="mismatch") for r in neg) for c in negchips)
        false[arm]={"false_chip_k":k,"independent_chips_n":n,"upper95":(None if not n else 1. if k==n else float(beta.ppf(.95,k+1,n-k)))}
    engineered=[r for r in rows if r["split_gold"]=="engineered" and r["window_role"]=="fixed_power"]
    result={"sessions":len(rows),"arm_submissions":len(flat),"legal":sum(a["valid"] for a in flat),
            "requests":sum(a["arm"].startswith("Q") for a in flat),
            "ollama_seconds":round(sum(a["seconds"] or 0 for a in flat),4),
            "E1":compare(e1,"E1"),"direction_only":compare(gold,"E1"),"E2":compare(e2,"E2"),
            "E2_engineered_all":compare(engineered,"E2"),"E2_engineered_visible":compare([r for r in engineered if r["split_visible"] is True],"E2"),
            "negative_guard":false,"window_roles":dict(Counter(r["window_role"] for r in rows)),
            "held_power_n":sum(a["arm"]=="Qold" and a["power_rmse"] is not None for a in flat),
            "held_relative_phase_n":sum(a["arm"]=="Qold" and a["relative_phase_rmse"] is not None for a in flat),
            "absolute_field_n":0}
    for name,data,fields in [("sessions",flat,list(flat[0])),("chips",chips,list(chips[0])),
        ("flow",flow,["source","role","status","n"]),("discordant",dis,["id","chip_id","arms","q_verdict","rule_verdict","q_model","rule_model","gold","split"])]:
        csv_out(out/(name+".csv"),data,fields)
    def stats(group):
        stats={}
        for arm in ("Qold","Rold","Qextra","Rextra","Min"):
            aa=[r["answers"][arm] for r in group]
            stats[arm]={"n":len(aa),"valid":sum(a["valid"] for a in aa),"unique":sum(a["verdict"] in ("under","over") for a in aa),
              "dual":sum(a["verdict"]=="undetermined" for a in aa),"alarm":sum(a["model"]=="mismatch" for a in aa),
              "pending_model":sum(a["model"]=="undetermined" for a in aa),
              "direction_correct":sum(r["branch_gold"] is not None and r["answers"][arm]["verdict"]==r["branch_gold"] for r in group),
              "direction_known":sum(r["branch_gold"] is not None for r in group),
              "branch_correct_missed_split":sum(r["branch_gold"] is not None and r["split_gold"] and r["split_visible"] is True and r["answers"][arm]["verdict"]==r["branch_gold"] and r["answers"][arm]["model"]!="mismatch" for r in group if r["split_gold"]),
              "branch_correct_on_visible_split":sum(r["branch_gold"] is not None and r["split_visible"] is True and r["answers"][arm]["verdict"]==r["branch_gold"] for r in group if r["split_gold"])}
        return stats
    result["native"]={k:stats(g) for k,g in {"primary":primary,"direction_only":gold,"E1_insufficient":[r for r in e1 if r["sufficiency"] is False],
       "E1_sufficient":[r for r in e1 if r["sufficiency"] is True],"E2":e2,"negative":neg,"engineered":engineered}.items()}
    atomic(out/"summary.json",result)
    return result
