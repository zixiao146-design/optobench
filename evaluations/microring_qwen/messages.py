"""Participant side. Constructs B/C/D from serialized public input and fitted templates only."""
import json
import numpy as np
from benchmarks.microring_v02.common import encode
from benchmarks.microring_v02.methods import design
from benchmarks.microring_v02.physics import wrap
from benchmarks.microring_v03.model_trial import TAG,OPTIONS
from .common import HERE,read_json

TEXT=read_json(HERE/"prompts.json")
ORIGINAL=("over","under")  # v0.3 encode() sorts dictionary keys.
SCHEMA={"type":"object","properties":{"p_under":{"type":"number","minimum":0,"maximum":1},
        "verdict":{"type":"string","enum":["under","over","undetermined"]},
        "model":{"type":"string","enum":["single_sufficient","mismatch","undetermined"]}},
        "required":["p_under","verdict","model"],"additionalProperties":False}


def serial(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def fmt(x):
    return None if not np.isfinite(x) else f"{x:.4f}"


def evidence(start,paid,fit,order,control):
    inst=start["instrument"]
    # The only Gaussian nuisance update here uses the paid reference port.
    mean=np.array(inst["ref_mean"])
    cov=np.diag(np.square(inst["ref_std"]))
    ref=paid.get("reference")
    link=inst["reference_link"]
    if ref and link=="static_linear":
        u=design(ref["x"],inst["coord_scale"])
        var=np.linalg.inv(np.linalg.inv(cov)+u.T@u/inst["ref_sigma"]**2)
        mean=mean+var@u.T@wrap(np.asarray(ref["values"])-u@mean)/inst["ref_sigma"]**2
        cov=var
    series={"opening":start["initial"],**paid}
    rows=[]
    for branch in order:
        j=0 if branch=="under" else 1
        modes=[("single",j)] if fit.scalar else [("single",j),("doublet",j+2)]
        for shape,k in modes:
            for name,obs in series.items():
                x=np.asarray(obs["x"],float)
                y=np.asarray(obs["values"],float)
                good=np.isfinite(y)
                x,y=x[good],y[good]
                phase=obs["channel"]!="power"
                noise=inst["ref_sigma"] if name=="reference" else inst["phase_sigma"] if phase else inst["power_sigma"]
                usable=True
                var=None
                if not phase:
                    pred=np.maximum(inst["power_floor"],fit.fits[k].predict_power(x))
                elif name=="reference":
                    usable=link=="static_linear" or link=="known"
                    pred=design(x,inst["coord_scale"])@np.array(inst["ref_mean"])
                    if link=="static_linear":
                        u=design(x,inst["coord_scale"])
                        var=u@np.diag(np.square(inst["ref_std"]))@u.T
                elif fit.scalar:
                    usable=link=="known" or (link=="shared" and ref is not None)
                    offset=ref["values"][0] if link=="shared" and ref else 0.
                    pred=wrap(fit.forecast[name][k,good]+offset)
                    if link=="shared" and ref:
                        noise=np.hypot(noise,inst["ref_sigma"])
                else:
                    usable=inst["phase_coherent"]
                    u=design(x,inst["coord_scale"])
                    pred=wrap(fit.forecast[name][k,good]+u@mean)
                    var=u@cov@u.T
                loc=np.unique(np.linspace(0,len(y)-1,min(3,len(y)),dtype=int))
                if control:
                    # All entries are direct copies of existing measurements, coordinates or instrument precision.
                    first=y
                    second=x
                    noise=inst["ref_sigma"] if name=="reference" else inst["phase_sigma"] if phase else inst["power_sigma"]
                    statistic=noise
                elif usable and len(y):
                    first=pred
                    second=wrap(y-pred) if phase else y-pred
                    covariance=noise**2*np.eye(len(y))+(0 if var is None else var)
                    statistic=np.sqrt(max(0.,second@np.linalg.solve(covariance,second)/len(y)))
                else:
                    first=second=np.full(len(y),np.nan)
                    statistic=np.nan
                rows.append([branch,shape,name,len(y),[fmt(a) for a in x[loc]],
                             [fmt(a) for a in first[loc]],[fmt(a) for a in second[loc]],fmt(statistic),fmt(noise)])
    legend=(["branch","shape","observed_block","valid_n","x_rad","observed_values","observed_x_rad","instrument_sigma","sigma"]
        if control else ["branch","shape","observed_block","valid_n","x_rad","candidate_prediction","observed_minus_predicted","rms_whitened","sigma"])
    return {"columns":legend,"frame":link,"coherent":inst["phase_coherent"],
            "units":"x and phase in radians; power normalized; angular residuals wrapped",
            "rows":rows}


def payload(start,paid,fit,arm,order=ORIGINAL,legal=()):
    select=arm=="select"
    schema=SCHEMA if not select else {"type":"object","properties":{"action":{"type":"string","enum":[*legal,"stop"]}},
                                       "required":["action"],"additionalProperties":False}
    templates={b:{"amplitude":[float(abs(z)) for z in fit.hold_fields[j]],
                  "phase":[float(a) for a in fit.forecast["phase_near"][j]]} for j,b in enumerate(("under","over"))}
    # Match the complete old canonical user message. Reorder candidate display only.
    content=json.loads(encode({"start":start,"paid":paid,"templates":templates,
                 "remaining":start["budget"]-sum(start["actions"][a]["cost"] for a in paid),"legal":list(legal)}))
    content["templates"]={b:content["templates"][b] for b in order}
    system=TEXT["system"]
    if arm in ("C","D"):
        content["supplement"]=evidence(start,paid,fit,order,arm=="D")
        system+=" "+TEXT["extra"]
    return {"model":TAG,"stream":False,"think":False,"format":schema,"options":OPTIONS,
            "messages":[{"role":"system","content":system},{"role":"user","content":serial(content)}]}
