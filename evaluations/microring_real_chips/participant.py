"""Blind terminal. Its entry point accepts one public trajectory, without chip or judge metadata."""
import json
import time
import numpy as np
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from evaluations.microring_evidence_controls.packet import packet,predictive_check,ORIGINAL
from evaluations.microring_evidence_controls.rules import features,decide
from evaluations.microring_evidence_controls.trial import quality
from evaluations.microring_qwen.adjudicate import answer_from_reply
from evaluations.microring_qwen.experiment import exchange
from evaluations.microring_qwen.common import json_digest
from .acquire import HERE

def evaluate(obs,folder,reverse,replay=False):
    stamp=time.monotonic()
    start=obs["start"];paid=obs["paid"]
    fit=Fitter(start,selection()["rule"])
    # Unavailable phase produces an empty template, with no added action or instrument reading.
    fit.forecast.setdefault("phase_near",np.empty((4,0)))
    cv=predictive_check(start,paid)
    order=tuple(reversed(ORIGINAL)) if reverse else ORIGINAL
    cfg=json.loads((HERE.parent/"microring_evidence_controls/results/design/plan.json").read_text())["rule"]
    rows={}
    for kind in ("old","extra"):
        body=packet(start,paid,fit,kind,order,cv)
        view=json.loads(body["messages"][1]["content"])
        f=features(view,cfg["exponent"],cfg["cv_weight"])
        if not replay:folder.mkdir(parents=True,exist_ok=True)
        qarm="Q"+kind
        saved=exchange(folder,qarm,body,replay)
        for arm in ([qarm,"Rold","Min"] if kind=="old" else [qarm,"Rextra"]):
            err=None;answer=None;nt=None
            try:
                if arm==qarm:decision,nt,_=quality(saved)
                else:decision=decide(f,arm,cfg)
                answer=answer_from_reply(fit,paid,0,decision)
                if any(len(answer[v])!=len(start["holdout_x"]) for v in ("field","phase","power")):raise ValueError("array dimensions")
            except (ValueError,KeyError,TypeError) as e:err=str(e)
            rows[arm]={"answer":answer,"error":err,"tokens":nt,"packet_sha256":json_digest(body),
                       "seconds":saved["seconds"] if arm==qarm else None,"fit_failed":fit.failed}
    return rows
