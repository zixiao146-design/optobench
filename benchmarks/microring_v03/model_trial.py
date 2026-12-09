"""Three matched, independently allocated local-client trials with retained failures."""
import json
from time import monotonic
from benchmarks.microring_v02.common import CONFIG,encode,json_digest,read_json,write_json
from benchmarks.microring_v02.external import TAG,MODEL,api,installed
from benchmarks.microring_v02.report import csv_publish
from .devices import capabilities,devices
from .lock import bound
from .matrix import selection
from .participant import Fitter
from .protocol import Session,perform,replay
from .settings import OUT,RUNS,allocation

ARMS=("numeric","model_select","model_terminal")
OPTIONS={"temperature":0,"seed":33091,"num_ctx":16384,"num_predict":160}


def model(start,h,legal,fit,choose,log):
    spec={"type":"object","properties":{"action":{"type":"string","enum":[*legal,"stop"]}}} if choose else {
        "type":"object","properties":{"p_under":{"type":"number","minimum":0,"maximum":1},
        "verdict":{"type":"string","enum":["under","over","undetermined"]},
        "model":{"type":"string","enum":["single_sufficient","mismatch","undetermined"]}}}
    spec.update(required=list(spec["properties"]),additionalProperties=False)
    templates={b:{"amplitude":[float(abs(z)) for z in fit.hold_fields[j]],
                  "phase":[float(a) for a in fit.forecast["phase_near"][j]]} for j,b in enumerate(("under","over"))}
    payload={"model":TAG,"stream":False,"think":False,"format":spec,"options":OPTIONS,
        "messages":[{"role":"system","content":"Optical microring benchmark. Use only the supplied public measurements. "
        "Choose an informative affordable action or stop. On final judgment keep both branches if evidence is insufficient. "
        "A static shared scalar reference can cancel a uniform offset. Independent drift cannot. "
        "A DUT spectrum carries shape. The numbers in templates are candidate predictions, not measurements."},
        {"role":"user","content":encode({"start":start,"paid":h,"templates":templates,
         "remaining":start["budget"]-sum(start["actions"][a]["cost"] for a in h),"legal":legal})}]}
    entry={"request_sha256":json_digest(payload),"kind":"select" if choose else "terminal"}
    log.append(entry)
    response=api("/api/chat",payload)
    entry["raw_response"]=response["message"]["content"]
    msg=json.loads(response["message"]["content"])
    if set(msg)!=set(spec["required"]):
        raise ValueError("model returned missing/extra keys")
    if choose and msg["action"] not in [*legal,"stop"]:
        raise ValueError("illegal model purchase")
    return msg


def failures(s,oracle,truth):
    from .judge import score
    mark=score(s,oracle)
    def attainable(path):
        return any(cost<=s.budget and set(path)<=set(k) and d>=3.29 and not truth["strict"]
                   for k,(cost,d,_) in oracle.items())
    path=list(s.history)
    wrong=any(attainable(path[:i]) and not attainable(path[:i+1]) for i in range(len(path)))
    early=not mark["observed_capable"] and attainable(path) and s.spent<s.budget
    return {**mark,"premature_stop":early,"wrong_purchase":wrong}


def run(verify=False):
    seed=bound("external")
    out=OUT/"external"
    cache=RUNS/"external"
    if not verify:
        cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    rows=[]
    blocked=None
    identity=cache/"model.json"
    if not verify and not identity.exists():
        info=None
        try:
            info=installed()
            if not info or info["digest"]!=MODEL["digest"]:
                blocked="localhost:11434 digest unavailable or mismatched"
        except OSError as exc:
            blocked=str(exc)
        write_json(identity,{"observed_digest":info.get("digest") if info else None,"blocked":blocked},private=True)
    actual=read_json(identity)
    blocked=actual["blocked"]
    cfg=selection()
    for j,(cell,idx) in enumerate(allocation("external")):
        case=devices(seed,cell,idx)[0]
        oracle=capabilities(case)
        b=(2,3,4)[j%3]
        fitter=Fitter(case.start,cfg["rule"])
        numeric_path=None
        for arm in ARMS:
            file=cache/f"{j:02d}-{arm}.json"
            uid=json_digest(["external",case.device,arm])[:32]
            if not file.exists():
                if verify:
                    raise ValueError("missing external trial")
                s=Session(case,b,uid)
                start=monotonic()
                calls=0
                log=[]
                err=None
                try:
                    if arm!="numeric" and blocked:
                        raise ValueError(blocked)
                    if arm=="numeric":
                        s,_=perform(case,b,"eig",fitter,cfg["orders"],uid)
                    else:
                        path=perform(case,b,"eig",fitter,cfg["orders"],uid)[0].history if arm=="model_terminal" else ()
                        while True:
                            legal=[a for a,sp in s.start["actions"].items() if sp["cost"]<=b-s.spent and a not in s.history]
                            if arm=="model_terminal":
                                action=next((a for a in path if a not in s.history),"stop")
                            elif legal:
                                calls+=1
                                action=model(s.start,s.history,legal,fitter,True,log)["action"]
                            else:
                                action="stop"
                            if action=="stop":
                                break
                            if s.exchange(fitter.request(action,s.history))["type"]!="observation":
                                raise ValueError("illegal selection")
                        s.exchange({"type":"stop"})
                        answer=fitter.answer(s.history,s.spent).copy()
                        if arm=="model_terminal":
                            calls+=1
                            reply=model(s.start,s.history,[],fitter,False,log)
                            answer.update(reply)
                            if reply["verdict"]!="undetermined":
                                answer.pop("alternatives",None)
                            branch=reply["verdict"] if reply["verdict"]!="undetermined" else ("under" if reply["p_under"]>=.5 else "over")
                            w=fitter.posterior(s.history)[0]
                            k=max((0,2) if branch=="under" else (1,3),key=lambda n:w[n])
                            h=fitter.hold_fields[k]
                            import numpy as np
                            answer.update(field=np.column_stack((h.real,h.imag)).tolist(),
                                          phase=np.angle(h).tolist(),power=fitter.hold_power[k].tolist())
                        if s.exchange(answer)["type"]!="accepted":
                            raise ValueError("model submission invalid")
                except (OSError,ValueError,KeyError,TypeError) as exc:
                    err=f"{type(exc).__name__}: {exc}"
                saved={"error":err,"log":log,"events":s.events,"cost":s.spent,"calls":calls,"seconds":round(monotonic()-start,3)}
                write_json(file,saved,private=True)
            saved=read_json(file)
            row=dict(cell="/".join(cell),budget=b,arm=arm,valid=saved["error"] is None,error=saved["error"],
                     cost=saved["cost"],calls=saved["calls"],seconds=saved["seconds"],
                     eligible=any(cost<=b and d>=3.29 and not case.truth["strict"] for cost,d,_ in oracle.values()))
            if row["valid"]:
                s=replay(case,saved["events"])
                if arm=="numeric":
                    numeric_path=s.history
                if arm=="model_terminal" and s.history!=numeric_path:
                    raise ValueError("terminal-only arm did not receive identical evidence")
                row.update(failures(s,oracle,case.truth))
            rows.append(row)
        print(f"external {j+1}/{len(allocation('external'))}",flush=True)
    csv_publish(out/"scores.csv",rows)
    summary={**actual,"tag":TAG,"required_digest":MODEL["digest"],"options":OPTIONS,"timeout_s":MODEL["timeout_s"],
             "attempts":len(rows),"valid":sum(r["valid"] for r in rows),"groups":len(allocation("external"))}
    write_json(out/"manifest.json",summary)
    return summary
