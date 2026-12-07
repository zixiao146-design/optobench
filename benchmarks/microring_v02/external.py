"""Optional local Ollama as an external decision participant with a numerical forecast scaffold."""

import json
import os
import time
from urllib import request

from .common import CONFIG, PUBLIC, STATE, encode, write_json
from .grade import grade
from .methods import Estimator, available
from .protocol import Session, perform, replay
from .report import csv_publish
from .runner import plan
from .simulate import cases_for_group, oracle

HOST="http://localhost:11434"
MODEL=CONFIG["external_model"]
TAG=MODEL["tag"]
TIMEOUT=MODEL["timeout_s"]
SEED=MODEL["seed"]
SCHEMA={"type":"object","properties":{
    "action":{"type":"string"},"p_under":{"type":"number","minimum":0,"maximum":1},
    "model":{"type":"string","enum":["single_sufficient","mismatch","undetermined"]}
},"required":["action","p_under","model"],"additionalProperties":False}


def api(path,body=None):
    req=request.Request(HOST+path,None if body is None else encode(body).encode(),
                        {"Content-Type":"application/json"})
    with request.urlopen(req,timeout=TIMEOUT) as r:
        return json.load(r)


def installed():
    return next((m for m in api("/api/tags").get("models",[]) if m["name"]==TAG),None)


def call(start, history, legal, remaining):
    prompt={"start":start,"observations":history,"remaining":remaining,"allowed":[*legal,"stop"]}
    response=api("/api/chat",{
        "model":TAG,"stream":False,"think":False,"keep_alive":"5m","format":SCHEMA,
        "messages":[{"role":"system","content":"Act on observations only. Reply with an allowed action, "
                     "a probability a<t, and single_sufficient/mismatch/undetermined. Stop if no benefit. "
                     "When only stop is allowed report your final probability and model."},
                    {"role":"user","content":encode(prompt)}],
        "options":{"temperature":0,"seed":SEED,"num_predict":100,"num_ctx":4096}
    })
    reply=json.loads(response["message"]["content"])
    if reply["action"] not in (*legal,"stop") or not 0<=reply["p_under"]<=1 or reply["model"] not in SCHEMA["properties"]["model"]["enum"]:
        raise ValueError("invalid model reply")
    diagnostics={key:response.get(key) for key in ("load_duration","total_duration","eval_count",
                                                   "prompt_eval_count","done_reason")}
    return reply,diagnostics


def participant(case,budget,active):
    session=Session(case,budget)
    estimator=Estimator(session.start)
    calls=[]
    if not active:
        fixed=perform(case,budget,"menu",estimator)
        for wanted in fixed.history:
            message=estimator.forecast_message(wanted,estimator.posterior(session.history))
            session.exchange(message)
    reply=None
    while len(calls)<=len(session.start["actions"]):
        remaining=budget-session.spent
        legal=available(session.start,session.history,remaining) if active else []
        reply,info=call(session.start,session.history,legal,remaining)
        calls.append(info)
        wanted=reply["action"]
        if wanted=="stop" or not legal:
            break
        message=estimator.forecast_message(wanted,estimator.posterior(session.history))
        message["p_under"]=reply["p_under"]
        session.exchange(message)
    session.exchange({"type":"stop"})
    result=estimator.final(session.history,session.spent)
    p=reply["p_under"]
    result.update(p_under=p,model=reply["model"],verdict="under" if p>=.95 else "over" if p<=.05 else "undetermined")
    # The same public fitter supplies both possible complex candidates; the model selects a branch.
    if result["verdict"]!="undetermined":
        weights,_,_=estimator.posterior(session.history)
        branch=(0,2) if result["verdict"]=="under" else (1,3)
        chosen=max(branch,key=lambda j:weights[j])
        result["field"]=[[float(z.real),float(z.imag)] for z in estimator.hold_fields[chosen]]
        result["power"]=estimator.hold_power[chosen].tolist()
    if session.exchange(result)["type"]!="accepted":
        raise ValueError("submission rejected by public protocol")
    return session,calls


def main(pilot=False):
    if pilot:
        started=time.monotonic()
        case=cases_for_group(CONFIG["development_seed"],1,32)[0]
        model=installed()
        try:
            _,calls=participant(case,0,False)
            result={"pilot_ok":True,"calls":calls}
        except (OSError,ValueError,KeyError) as error:
            result={"pilot_ok":False,"error":f"{type(error).__name__}: {error}"}
        result.update(seconds=round(time.monotonic()-started,2),model=model)
        write_json(STATE/"external-pilot.json",result,private=True)
        print(encode(result),flush=True)
        return
    seed,manifest=plan("sealed",None)
    out=PUBLIC/"external"
    rows=[]
    experiment={"tag":TAG,"timeout_s":TIMEOUT,"temperature":0,"requested_seed":SEED,
                "seed_note":"Ollama option set; backend determinism unverified",
                "scaffold":"Identical public numerical fit for forecast arrays. The model chooses action and final probabilities.",
                "sealed_mapping_sha256":manifest["mapping_sha256"]}
    try:
        model=installed()
    except (OSError,ValueError) as error:
        write_json(out/"manifest.json",{**experiment,"completed_model_sessions":0,
                                       "blocked":str(error)})
        return
    if model is None or model.get("digest")!=MODEL["digest"]:
        write_json(out/"manifest.json",{**experiment,"completed_model_sessions":0,
                                       "blocked":"configured local version absent or digest mismatch"})
        return
    experiment["digest"]=model["digest"]
    experiment["quantization"]=model.get("details",{}).get("quantization_level")
    checkpoint=STATE/"private"/"model"/manifest["mapping_sha256"][:18]
    for cell in range(12):
        stage=checkpoint/f"{cell:02d}.json"
        if stage.is_file():
            from .common import read_json
            rows.extend(read_json(stage))
            continue
        prior_count=len(rows)
        per=manifest["per_cell"]
        selected=4+cell
        case=cases_for_group(seed,cell*per+selected,per)[0]
        reference=oracle(case)
        budget=CONFIG["budgets"][cell%4]
        base={"mechanism":case.truth["mechanism"],"difficulty":case.truth["difficulty"],
              "budget":budget,"unit":f"subset-{cell+1:02d}"}
        for name in ("initial","fixed","eig","joint","menu"):
            s=perform(case,budget,name)
            rows.append({**base,"method":name,"status":"ok",**grade(replay(case,s.events),reference)})
        for active in (False,True):
            name="local_active" if active else "local_fixed"
            started=time.monotonic()
            try:
                evaluated,calls=participant(case,budget,active)
                outcome=grade(replay(case,evaluated.events),reference)
                rows.append({**base,"method":name,"seconds":round(time.monotonic()-started,3),
                             "calls":len(calls),"status":"ok",**outcome})
                write_json(STATE/"private"/"model"/f"{cell}-{name}.json",
                           {"events":evaluated.events,"calls":calls},private=True)
            except (OSError,ValueError,KeyError) as error:
                rows.append({**base,"method":name,"status":"timeout" if isinstance(error,TimeoutError) else "failed",
                             "seconds":round(time.monotonic()-started,3),"error":f"{type(error).__name__}: {error}"})
        write_json(stage,rows[prior_count:],private=True)
        csv_publish(out/"scores.csv",rows)
        succeeded=sum(r["status"]=="ok" and r["method"].startswith("local_") for r in rows)
        write_json(out/"manifest.json",{**experiment,"completed_model_sessions":succeeded,
            "attempted_model_sessions":2*(cell+1),"target_model_sessions":24,
            "finished_units":cell+1})
        print(f"Ollama {cell+1}/12; successful model sessions {succeeded}",flush=True)
    if rows:
        succeeded=sum(r["status"]=="ok" and r["method"].startswith("local_") for r in rows)
        csv_publish(out/"scores.csv",rows)
        write_json(out/"manifest.json",{**experiment,"completed_model_sessions":succeeded,
                   "attempted_model_sessions":24,"target_model_sessions":24,"finished_units":12})
