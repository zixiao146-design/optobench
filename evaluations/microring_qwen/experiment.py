"""Run or independently replay one group at a time. Model replies never enter another request."""
import contextlib
import fcntl
import json
import os
import random
import signal
import time
from pathlib import Path
from urllib import request,error
from benchmarks.microring_v02.external import installed,MODEL
from benchmarks.microring_v03.devices import devices,capabilities
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import perform,Session,replay
from .messages import payload,ORIGINAL
from .allocation import allocation_small
from .adjudicate import answer_from_reply,parsed,prefix,row
from .common import STATE,ARMS,read_json,write_json,json_digest,encode


class ReplyError(ValueError):
    pass


def identity():
    info=installed()
    if not info or info["digest"]!=MODEL["digest"]:
        raise RuntimeError("localhost:11434/api/tags missing the frozen model digest")
    return {"model":info["name"],"digest":info["digest"],"quantization":info["details"]["quantization_level"]}


def exchange(folder,key,body,verify):
    """A written intent without a response is an unknown attempt; never resample it."""
    path=folder/(key+".json")
    intent=folder/(key+".intent.json")
    checksum=json_digest(body)
    if intent.exists():
        if read_json(intent)!={"request":body,"sha256":checksum}:
            raise ValueError("recorded request differs: "+str(intent))
    elif verify:
        raise FileNotFoundError(intent)
    else:
        write_json(intent,{"request":body,"sha256":checksum},private=True)
        begin=time.monotonic()
        http=request.Request("http://localhost:11434/api/chat",data=encode(body).encode(),headers={"Content-Type":"application/json"})
        raw=None
        problem=None
        try:
            with request.urlopen(http,timeout=MODEL["timeout_s"]) as response:
                raw=response.read().decode("utf-8")
        except error.HTTPError as exc:
            problem=f"HTTP {exc.code}: "+exc.read().decode("utf-8",errors="replace")[:2500]
        except (OSError,UnicodeError) as exc:
            problem=f"{type(exc).__name__}: {exc}"
        write_json(path,{"sha256":checksum,"error":problem,"raw":raw,"seconds":round(time.monotonic()-begin,6)},private=True)
    if not path.exists():
        if verify:
            raise FileNotFoundError(path)
        write_json(path,{"sha256":checksum,"error":"interrupted after durable intent; outcome unknown",
                         "raw":None,"seconds":None},private=True)
    saved=read_json(path)
    if saved["sha256"]!=checksum:
        raise ValueError("response belongs to a different request")
    return saved


def order_for(record,arm):
    reverse=record["reverse"]^(arm.endswith("swap"))
    return tuple(reversed(ORIGINAL)) if reverse else ORIGINAL


def check_numeric_transform(start,history,fit):
    # Run the numerical terminal on decoded public data from each presentation.
    # Also round-trip branch names, the candidate arrays and probabilities.
    baseline=fit.answer(history,sum(start["actions"][a]["cost"] for a in history))
    for order in (ORIGINAL,tuple(reversed(ORIGINAL))):
        view=json.loads(payload(start,history,fit,"C",order)["messages"][1]["content"])
        assert tuple(view["templates"])==order
        assert list(dict.fromkeys(r[0] for r in view["supplement"]["rows"]))==list(order)
        other=Fitter(view["start"],fit.rule)
        fresh=other.answer(view["paid"],baseline["cost"])
        if encode(fresh)!=encode(baseline):
            raise ValueError("numeric terminal changed under the display transform")
        for label,template in view["templates"].items():
            i=0 if label=="under" else 1
            assert template["amplitude"]==[float(abs(z)) for z in other.hold_fields[i]]
            assert template["phase"]==[float(v) for v in other.forecast["phase_near"][i]]


def run_group(split,seed,record,verify=False):
    group=record["group"]
    folder=STATE/split/group
    cases=devices(seed,tuple(record["cell"]),record["index"])
    case=cases[record["twin_coin"]%len(cases)]
    cfg=selection()
    fit=Fitter(case.start,cfg["rule"])
    oracle=capabilities(case)
    numeric=perform(case,record["budget"],"eig",fit,cfg["orders"],record["uid"])[0]
    if record.get("stability") or split in ("pilot","promptcheck","live"):
        check_numeric_transform(numeric.start,numeric.history,fit)
    arms={"pilot":["A","B","C"],"promptcheck":list(ARMS),"live":["B"]}.get(split,list(ARMS))
    if record.get("stability"):
        arms += [arm+suffix for arm in ("B","C","D") for suffix in ("swap","repeat")]
    if record.get("selection"):
        arms += ["select"]
    random.Random(json_digest([group,"arms"])).shuffle(arms)
    rows=[]
    bundle={}
    for arm in arms:
        logs=[]
        problem=None
        if arm=="A":
            session=numeric
        else:
            session=Session(case,numeric.budget,record["uid"]) if arm=="select" else prefix(case,numeric.events)
            def ask(kind,legal=()):
                order=ORIGINAL if kind=="select" else order_for(record,arm)
                body=payload(session.start,session.history,fit,kind,order,legal)
                key=f"{arm}-{len(logs)}"
                saved=exchange(folder,key,body,verify)
                diag={"key":key,"seconds":saved["seconds"],"sha256":saved["sha256"],
                      "user_bytes":len(body["messages"][1]["content"].encode("utf8"))}
                logs.append(diag)
                if saved["error"]:
                    raise ReplyError(saved["error"])
                try:
                    response=json.loads(saved["raw"])
                    diag.update({k:response.get(k) for k in ("eval_count","prompt_eval_count","total_duration","done_reason")})
                    return parsed(json.loads(response["message"]["content"]),kind=="select",legal)
                except (ValueError,TypeError,KeyError) as exc:
                    raise ReplyError(f"{type(exc).__name__}: {exc}") from exc
            try:
                if arm=="select":
                    while True:
                        remaining=session.budget-session.spent
                        legal=[a for a,m in session.start["actions"].items() if a not in session.history and m["cost"]<=remaining]
                        a=ask("select",legal)["action"] if legal else "stop"
                        if a=="stop":
                            break
                        if session.exchange(fit.request(a,session.history))["type"]!="observation":
                            raise ValueError("numerical selection host failed to exchange")
                    session.exchange({"type":"stop"})
                    final=fit.answer(session.history,session.spent)
                else:
                    decision=ask(arm[0])
                    final=answer_from_reply(fit,session.history,session.spent,decision)
                accepted=session.exchange(final)
                if accepted["type"]!="accepted":
                    raise ReplyError(encode(accepted))
            except ReplyError as exc:
                problem=str(exc)
        if problem is None:
            session=replay(case,session.events)
        metrics=row(session,oracle,valid=problem is None)
        if arm!="select" and session.history!=numeric.history:
            raise ValueError("terminal arms received different observations")
        result={"group":group,"cell":"/".join(record["cell"]),"budget":numeric.budget,"arm":arm,
                "order":"/".join(ORIGINAL if arm=="select" else order_for(record,arm)),
                "evidence_sha256":json_digest(session.history),"opening_sha256":json_digest(session.start),
                "error":problem,"seconds":sum(x["seconds"] or 0 for x in logs),"calls":len(logs),
                "prompt_tokens":sum(x.get("prompt_eval_count") or 0 for x in logs),
                "user_bytes":sum(x["user_bytes"] for x in logs),**metrics}
        # Expose any tie-breaking difference between A and the public model interface.
        if arm=="A":
            reply={k:numeric.answer[k] for k in ("verdict","p_under","model")}
            check=prefix(case,numeric.events)
            check.exchange(answer_from_reply(fit,check.history,check.spent,reply))
            control=row(check,oracle)
            result["interface_same_field"]=numeric.answer["field"]==check.answer["field"]
            result["interface_same_joint"]=control["joint"]==result["joint"]
            if split=="blind":
                result.update(interface_joint=control["joint"],interface_rmse=control["rmse"],
                              interface_prediction=control["prediction"])
        rows.append(result)
        bundle[arm]={"events":session.events,"requests":logs,"score":result}
    dest=folder/"group.json"
    if verify:
        if encode(read_json(dest))!=encode(bundle):
            raise ValueError("independent transcript or scores differ: "+group)
    else:
        write_json(dest,bundle,private=True)
    return rows


def assignments(split):
    if split=="blind":
        from .lock import official
        return official()
    return allocation_small(split)


def execute(split,verify=False):
    samples=assignments(split)
    if verify:
        return [r for seed,record in samples for r in run_group(split,seed,record,True)]
    identity()
    directory=STATE/split
    directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    rows=[]
    stop=False
    def interrupt(*_):
        nonlocal stop
        stop=True
    with (directory/".lock").open("a") as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prev={sig:signal.signal(sig,interrupt) for sig in (signal.SIGINT,signal.SIGTERM)}
        try:
            for i,(seed,rec) in enumerate(samples):
                dest=directory/rec["group"]/"group.json"
                if dest.exists():
                    rows.extend(r["score"] for r in read_json(dest).values())
                else:
                    rows.extend(run_group(split,seed,rec))
                if i==0 or (i+1)%12==0 or i+1==len(samples) or stop:
                    print(f"{split} {i+1}/{len(samples)} groups committed",flush=True)
                if stop:
                    raise SystemExit(130)
        finally:
            for sig,handler in prev.items():
                signal.signal(sig,handler)
    return rows
