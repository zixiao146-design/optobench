"""The judge supplies one immutable numerical trajectory; terminal readers receive only public packets."""
import fcntl
import json
import random
import signal
import time
from benchmarks.microring_v03.devices import devices,capabilities
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import perform,replay
from evaluations.microring_qwen.experiment import identity,exchange
from evaluations.microring_qwen.adjudicate import parsed,prefix,row,answer_from_reply
from .allocation import public_split
from .common import HERE,STATE,ARMS,QARMS,encode,json_digest,read_json,write_json
from .packet import packet,predictive_check,ORIGINAL
from .rules import features,decide,DEFAULT
from .judge import visible_distance,truth_flags


def prepare(seed,rec):
    cell=tuple(rec["cell"])
    cs=devices(seed,cell,rec["index"])
    case=cs[rec["coin"]%len(cs)]
    config=selection()
    begin=time.monotonic()
    fit=Fitter(case.start,config["rule"])
    numeric=perform(case,rec["budget"],"eig",fit,config["orders"],rec["uid"])[0]
    fit_s=time.monotonic()-begin
    begin=time.monotonic()
    cv=predictive_check(numeric.start,numeric.history)
    cv_s=time.monotonic()-begin
    oracle=capabilities(case)
    vis=visible_distance(case,numeric)
    labels=truth_flags(case,numeric,oracle,vis)
    return case,fit,numeric,cv,oracle,labels,{"fit_and_selection_s":round(fit_s,6),"cv_s":round(cv_s,6)}


def kind(arm):
    return {"Min":"old","DualSingle":"old","AllAlarm":"old","A":"old"}.get(arm,arm[1:].lower())


def decode(body):
    return json.loads(body["messages"][1]["content"])


def quality(saved):
    if saved["error"]:
        raise ValueError(saved["error"])
    response=json.loads(saved["raw"])
    if response.get("done_reason")=="length":
        raise ValueError("generation length limit")
    count=response.get("prompt_eval_count")
    if count is None or count>=16384-160:
        raise ValueError("unverified input length or context limit")
    return parsed(json.loads(response["message"]["content"])),int(count),response.get("created_at")


def group_run(split,seed,rec,cfg,verify=False):
    folder=STATE/split/rec["group"]
    case,fit,s,cv,oracle,labels,timing=prepare(seed,rec)
    dest=folder/"group.json"
    if verify:
        saved_group=read_json(dest)
        timing=saved_group["timing"]
        replay(case,saved_group["numeric_events"])
    order=tuple(reversed(ORIGINAL)) if rec["reverse"] else ORIGINAL
    cache={}
    def rendered(k,o):
        if (k,o) not in cache:
            cache[k,o]=packet(s.start,s.history,fit,k,o,cv)
        return cache[k,o]
    def decision(arm,body):
        return decide(features(decode(body),cfg["exponent"],cfg["cv_weight"]),arm,cfg)
    if split in ("pilot","live") or rec.get("stability"):
        for a in ("Min","Rold","Rsingle","Rextra","Recho"):
            v1=decision(a,rendered(kind(a),order))
            v2=decision(a,rendered(kind(a),tuple(reversed(order))))
            assert v1==v2,("rule changed under display permutation",a)
    arms=list(ARMS) if split!="live" else ["Qextra"]
    if split=="modelcal":
        arms=["A","Qold","Rold","Qextra","Rextra"]
    if rec.get("stability"):
        arms.extend(a+suf for a in QARMS for suf in ("_swap","_repeat"))
    random.Random(json_digest([rec["group"],"arm order"])).shuffle(arms)
    results={};scores=[]
    for arm in arms:
        base=arm.split("_")[0]
        display=tuple(reversed(order)) if arm.endswith("_swap") else order
        body=rendered(kind(base),display)
        sec=0.;nt=0;err=None;first=None;stamp=None
        compared_array=None
        ss=prefix(case,s.events)
        if base=="A":
            verdict={k:s.answer[k] for k in ("model","p_under","verdict")}
            compared_array=json_digest(s.answer["field"])
        elif base.startswith("Q"):
            saved=exchange(folder,arm,body,verify)
            sec=saved["seconds"] or 0.
            try:
                verdict,nt,stamp=quality(saved)
            except (ValueError,TypeError,KeyError) as e:
                err=f"{type(e).__name__}: {e}"
        else:
            verdict=decision(base,body)
        if err is None:
            first=answer_from_reply(fit,ss.history,ss.spent,verdict)
            response=ss.exchange(first)
            if response["type"]!="accepted":
                err=encode(response)
        mark=row(ss,oracle,err is None)
        if err is None and mark["sufficient"]!=labels["sufficient"]:
            raise ValueError("judge disagreement")
        result={"group":rec["group"],"panel":rec["panel"],"stress":rec.get("stress"),"cell":"/".join(rec["cell"]),
                "arm":arm,"budget":s.budget,"order":"/".join(display),"packet_sha256":json_digest(body) if base!="A" else None,
                "evidence_sha256":json_digest([s.start,s.history]),"renderer":"frozen-v03-model-eval/answer_from_reply",
                "field_sha256":json_digest(first["field"]) if first is not None else None,"native_field_sha256":compared_array,
                "native_joint":row(s,oracle)["joint"] if base=="A" else None,"model_seconds":sec,"prompt_tokens":nt,
                "rendered_bytes":len(encode(body).encode()) if base!="A" else None,"error":err,"server_time":stamp,
                "cv_evaluable":bool(cv),**timing,**labels,**mark}
        results[arm]={"score":result,"answer":first}
        scores.append(result)
    bundle={"numeric_events":s.events,"arms":results,"timing":timing,"acquisition_cost":s.spent}
    if verify:
        if encode(saved_group)!=encode(bundle):
            raise ValueError("replay differs for "+rec["group"])
    else:
        write_json(dest,bundle,private=True)
    return scores


def run(split,verify=False):
    if split=="blind":
        from .freeze import official
        samples=official()
        cfg=read_json(HERE/"results/design/plan.json")["rule"]
    else:
        samples=public_split(split)
        cfg=DEFAULT if split in ("pilot","modelcal") else read_json(HERE/"results/design/plan.json")["rule"]
    if verify:
        return [r for seed,rec in samples for r in group_run(split,seed,rec,cfg,True)]
    identity()
    folder=STATE/split
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    stop=False
    def interrupt(*_):
        nonlocal stop
        stop=True
    records=[]
    with (folder/".lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        handlers={sig:signal.signal(sig,interrupt) for sig in (signal.SIGINT,signal.SIGTERM)}
        try:
            for i,(seed,rec) in enumerate(samples,1):
                dest=folder/rec["group"]/"group.json"
                if dest.exists():
                    records.extend(v["score"] for v in read_json(dest)["arms"].values())
                else:
                    records.extend(group_run(split,seed,rec,cfg))
                if i==1 or i%12==0 or i==len(samples) or stop:
                    print(f"{split} {i}/{len(samples)} groups committed",flush=True)
                if stop:
                    raise SystemExit(130)
        finally:
            for sig,h in handlers.items():
                signal.signal(sig,h)
    return records
