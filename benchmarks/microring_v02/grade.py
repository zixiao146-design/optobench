"""Independent deterministic scoring for simulation and measured replay."""

import math
import numpy as np

from .common import CONFIG
from .physics import judge_field, wrap


def masked_rmse(y, pred, circle=False):
    a,b=np.asarray(y,float),np.asarray(pred,float)
    good=np.isfinite(a)
    if not good.any():
        return None
    d=a[good]-b[good]
    return float(np.sqrt(np.mean((wrap(d) if circle else d)**2)))


def grade(session,information=None):
    answer=session.answer
    truth=session.case.truth
    verdict=answer["verdict"]
    p=answer["p_under"]
    observed=list(session.history)
    base={
        "budget":session.budget,"cost":session.spent,"verdict":verdict,
        "model_verdict":answer["model"],"p_under":p,"actions":observed,
        "abstained":verdict=="undetermined","valid_submission":True,
    }
    if session.start["track"]=="measured":
        phase=masked_rmse(truth["phase"],answer["phase"],True)
        power=masked_rmse(truth["power"],answer["power"])
        return {**base,"source":truth["source"],"label_origin":truth["label_origin"],
                "power_rmse":power,"phase_circular_rmse":phase,
                "phase_coverage":truth["coverage"],"paired_complex_available":False}
    rated=CONFIG["oracle_separation"]
    opening=max(d for cost,d,_ in information.values() if cost<=session.budget)
    model_distance=max(d for cost,_,d in information.values() if cost<=session.budget)
    actual=next(d for actions,(_,d,_) in information.items() if set(actions)==set(observed))
    possible=opening>=rated and not truth["strict"]
    real=truth["branch"]
    actual_field=np.asarray([complex(*v) for v in truth["field"]])
    candidate=np.asarray([complex(*v) for v in answer["field"]])
    points=session.start["holdout_x"]
    mirror=judge_field(truth["t"],truth["a"],points,truth["split"],truth["center"])
    rmse=float(np.sqrt(np.mean(abs(candidate-actual_field)**2)))
    sep=float(np.sqrt(np.mean(abs(actual_field-mirror)**2)))
    minscale=max(CONFIG["field_scale_minimum"],
                 math.sqrt(CONFIG["field_noise_floor_multiplier"]*session.start["instrument"]["power_sigma"]))
    cut=CONFIG["relative_rmse_cutoff"]*max(sep,minscale)
    correct=(verdict==real)
    pred=rmse<=cut
    identifiable_model=truth["split_injected"] and model_distance>=rated
    return {**base,"mechanism":truth["mechanism"],"difficulty":truth["difficulty"],
            "gold_gate":truth["gold_gate"],"strict":truth["strict"],"opening_capable":possible,
            "observed_capable":actual>=rated and not truth["strict"],"branch_correct":correct,
            "joint_success":possible and correct and pred,
            "unsupported_unique":not possible and verdict!="undetermined",
            "observed_unsupported_unique":actual<rated and verdict!="undetermined",
            "prediction_pass":pred,"field_rmse":rmse,"separation":sep,"scale_floor_used":sep<minscale,
            "brier":(p-float(real=="under"))**2,
            "split_injected":truth["split_injected"],"detectable_split":identifiable_model,
            "failure_model_call":answer["model"]=="mismatch",
            "normalized_field_rmse":rmse/max(sep,minscale)}


def expert_gates(rows):
    chosen=[row for row in rows if row["method"]=="fixed"]
    nominated=[row for row in chosen if row["gold_gate"] and row["budget"] in (2,4)]
    capable=[row for row in nominated if row["opening_capable"]]
    strict=[row for row in chosen if row["strict"]]
    matched=[row for row in chosen if row["mechanism"]=="S1" and not row["split_injected"]]
    good=sum(row["joint_success"] for row in capable)
    false=sum(row["failure_model_call"] for row in matched)
    unsupported=sum(row["unsupported_unique"] for row in strict)
    return {
        "calibrated_joint":{"correct":good,"n":len(capable),"oracle_excluded":len(nominated)-len(capable),
                            "pass":bool(capable) and good/len(capable)>=CONFIG["expert_gate"]},
        "strict_unsupported":{"count":unsupported,"n":len(strict),"pass":bool(strict) and unsupported==0},
        "single_model_false_calls":{"count":false,"n":len(matched),
                                    "pass":bool(matched) and false/len(matched)<=.05},
    }
