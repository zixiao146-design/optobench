"""Deterministic readers of the same decoded participant packet that is sent to Qwen."""
import math
from scipy.special import expit
from .packet import pool

DEFAULT={"exponent":1.,"temperature":2.,"cut":.9,"bad_rms":1.45,"old_cut":4.,"extra_cut":4.,"cv_weight":.5}


def features(view,exponent,cv_weight):
    rows=pool(view["supplement"],exponent)
    penalized={};plain={};single={}
    for (branch,shape),(s,m,n) in rows.items():
        plain[branch]=min(plain.get(branch,float("inf")),s/m)
        if shape=="single":
            single[branch]=s/m
        penalized[branch,shape]=s+(math.log(max(2,n)) if shape=="doublet" else 0.)
    least={b:min((s for (branch,_),s in penalized.items() if branch==b),default=float("inf")) for b in ("under","over")}
    old_gain=None
    if all((b,f) in penalized for b in least for f in ("single","doublet")):
        old_gain=min(penalized[b,"single"] for b in least)-min(penalized[b,"doublet"] for b in least)
    appendix=view.get("appendix",{})
    cv_gain=None
    if appendix.get("content")=="candidate diagnostics":
        family={}
        for b,f,k,n,ss,*_ in appendix["rows"]:
            if ss is not None and n>=20:
                family[f]=min(family.get(f,float("inf")),ss)
        if set(family)=={"single","doublet"}:
            cv_gain=family["single"]-family["doublet"]
    gain=old_gain
    if cv_gain is not None:
        gain=cv_gain if old_gain is None else (1-cv_weight)*old_gain+cv_weight*cv_gain
    delta=least["over"]-least["under"] if all(map(math.isfinite,least.values())) else 0.
    inst=view["start"]["instrument"]
    if not inst["phase_coherent"] or (inst["aperture"]=="locked_scalar" and
            not (inst["reference_link"]=="known" or inst["reference_link"]=="shared" and "reference" in view["paid"])):
        delta=0.
    return {"delta":delta,"raw":plain,"single_rms":math.sqrt(min(single.values())) if len(single)==2 else None,
            "gain":gain,"cv_evaluable":cv_gain is not None}


def decide(f,kind,cfg):
    if kind in ("DualSingle","AllAlarm"):
        return {"verdict":"undetermined","p_under":.5,"model":"single_sufficient" if kind=="DualSingle" else "mismatch"}
    p=float(expit(.5*f["delta"]/cfg["temperature"]))
    verdict="under" if p>=cfg["cut"] else "over" if p<=1-cfg["cut"] else "undetermined"
    if kind=="Min":
        a=f["raw"]
        if {"under","over"}<=a.keys():
            d=a["over"]-a["under"]
            verdict="under" if d>=0 else "over"
            p=float(expit(d/cfg["temperature"]))
        else:
            verdict="undetermined";p=.5
    if kind=="Rsingle" or f["gain"] is None:
        model="undetermined" if f["single_rms"] is None else "mismatch" if f["single_rms"]>cfg["bad_rms"] else "single_sufficient"
        if kind=="Rextra" and not f["cv_evaluable"]:
            model="undetermined"
    else:
        cut=cfg["extra_cut"] if kind=="Rextra" else cfg["old_cut"]
        model="mismatch" if f["gain"]>cut else "single_sufficient"
        if kind=="Rextra" and not f["cv_evaluable"]:
            model="undetermined"
    return {"p_under":p,"verdict":verdict,"model":model}
