"""Participant side. The only input arrays are the opening and the purchased measurements."""
import json
import math
import numpy as np
from benchmarks.microring_v02.methods import fit as fit_candidates
from evaluations.microring_qwen.messages import payload as legacy,serial,ORIGINAL
from .common import HERE,read_json,json_digest

VERSION="microring-evidence/1"
PROMPT=(" Decide the coupling direction, sufficiency for a unique direction, and single-mode applicability separately. "
        "A unique direction may coexist with mismatch. Preserve both directions when their relative support is inadequate. "
        "Large errors for both single-mode candidates can indicate mismatch. A more flexible fit can improve by chance. "
        "Use the table units, point counts, complexity and independent visible-point prediction when available. "
        "A null is unavailable. A raw-data echo contains repeated observations. Answer using the given JSON schema.")
CV_COLUMNS=["branch","family","free_parameters","out_of_fold_n","out_of_fold_chi2","out_of_fold_rms",
            "all_blocks_chi2","all_blocks_n","bic_penalty"]
ECHO_COLUMNS=["branch","family","block_n","visible_n","observed_power","observed_x","observed_power","visible_n","sigma"]


def q(x):
    return round(float(x),5) if x is not None and np.isfinite(x) else None


def pool(table,exponent=1.):
    scores={}
    for branch,shape,name,n,_,__,___,rms,_sigma in table["rows"]:
        if name=="reference" or not n or rms is None:
            continue
        c=scores.setdefault((branch,shape),[0.,0.,0])
        mass=n**exponent
        c[0]+=mass*float(rms)**2
        c[1]+=mass
        c[2]+=n
    return scores


def predictive_check(start,paid):
    obs=[start["initial"]]+([paid["power_detail"]] if "power_detail" in paid else [])
    x=np.concatenate([v["x"] for v in obs])
    y=np.concatenate([np.asarray(v["values"],float) for v in obs])
    mask=np.isfinite(x)&np.isfinite(y)
    x,y=x[mask],y[mask]
    unique,ind=np.unique(x,return_inverse=True)
    if len(unique)<20 or np.ptp(unique)<.12 or min(np.sum(unique<0),np.sum(unique>0))<5:
        return {}
    floor=start["instrument"]["power_floor"]
    sigma=start["instrument"]["power_sigma"]
    errors={}
    try:
        for fold in (0,1):
            test=ind%2==fold
            training={**start,"initial":{"x":x[~test].tolist(),"values":y[~test].tolist()}}
            candidates=fit_candidates(training)
            for k,item in enumerate(candidates):
                label=(item.branch,"single" if k<2 else "doublet")
                delta=(np.maximum(floor,item.predict_power(x[test]))-y[test])/sigma
                out=errors.setdefault(label,[0.,0])
                out[0]+=float(delta@delta)
                out[1]+=len(delta)
    except (ValueError,RuntimeError,FloatingPointError,np.linalg.LinAlgError):
        return {}
    return errors


def extra(view,cv,order,echo):
    table=view["supplement"]
    scores=pool(table)
    start=view["start"]
    x=start["initial"]["x"]
    y=[v for v in start["initial"]["values"] if v is not None]
    ss=[];rows=[]
    for branch in order:
        item=scores.get((branch,"single"))
        ss.append(math.sqrt(item[0]/item[1]) if item else None)
        for shape,k in (("single",5),("doublet",6)):
            total=scores.get((branch,shape))
            hold=cv.get((branch,shape))
            if echo:
                rows.append([branch,shape,len(x),len(y),q(y[0]) if y else None,q(x[0]) if x else None,
                             q(y[-1]) if y else None,len(y),q(start["instrument"]["power_sigma"])])
            else:
                rows.append([branch,shape,k,hold[1] if hold else 0,q(hold[0]) if hold else None,
                             q(math.sqrt(hold[0]/hold[1])) if hold else None,q(total[0]) if total else None,
                             total[2] if total else 0,q(k*math.log(total[2])) if total and total[2]>k else None])
    pair=([q(abs(ss[0]-ss[1])),q(min(ss))] if all(v is not None for v in ss) else [None,None])
    return {"version":VERSION,"content":"raw-data echo" if echo else "candidate diagnostics",
            "columns":ECHO_COLUMNS if echo else CV_COLUMNS,"rows":rows,
            "contrast_columns":["first_observed_power","last_observed_power"] if echo else ["absolute_single_rms_gap","best_absolute_single_rms"],
            "contrast":[q(y[0]),q(y[-1])] if echo and y else [None,None] if echo else pair,
            "folds":"alternating distinct visible power coordinates, two held-out folds; physical field targets excluded",
            "metric_units":"x radians, powers normalized, chi2 and RMS in instrument-noise units"}


def packet(start,paid,fit,kind,order=ORIGINAL,cv=None):
    original=legacy(start,paid,fit,"C",order)
    if kind=="old":
        return original
    view=json.loads(original["messages"][1]["content"])
    if kind=="single":
        view["supplement"]["rows"]=[r for r in view["supplement"]["rows"] if r[1]=="single"]
        content=serial(view)
    elif kind in ("extra","echo"):
        diagnostics=serial({**view,"appendix":extra(view,cv or {},order,False)})
        echo=serial({**view,"appendix":extra(view,cv or {},order,True)})
        # Whitespace after a JSON document is inert for the table reader. Match prompt bytes per device.
        size=max(len(diagnostics.encode()),len(echo.encode()))
        content=diagnostics if kind=="extra" else echo
        content+=" "*(size-len(content.encode()))
    else:
        raise ValueError(kind)
    original["messages"][0]["content"]+=PROMPT
    original["messages"][1]["content"]=content
    return original
