"""Read the frozen judge's outputs. Branch, applicability and field are separate outcomes."""
import math
import numpy as np
from benchmarks.microring_v02.common import CONFIG
from benchmarks.microring_v03.model_trial import failures
from benchmarks.microring_v03.judge import score
from benchmarks.microring_v03.protocol import Session


def answer_from_reply(fit,history,spent,reply):
    """v0.3 model terminal: a model verdict selects a public within-branch numerical template."""
    answer=fit.answer(history,spent).copy()
    answer.update(reply)
    verdict=reply["verdict"]
    if verdict!="undetermined":
        answer.pop("alternatives",None)
    branch=verdict if verdict!="undetermined" else ("under" if reply["p_under"]>=.5 else "over")
    weights=fit.posterior(history)[0]
    k=max((0,2) if branch=="under" else (1,3),key=lambda i:weights[i])
    h=fit.hold_fields[k]
    answer.update(field=np.column_stack((h.real,h.imag)).tolist(),phase=np.angle(h).tolist(),
                  power=fit.hold_power[k].tolist())
    return answer


def parsed(msg,select=False,legal=()):
    if select:
        if not isinstance(msg,dict) or set(msg)!={"action"} or msg["action"] not in [*legal,"stop"]:
            raise ValueError("invalid action reply")
        return msg
    if not isinstance(msg,dict) or set(msg)!={"p_under","verdict","model"}:
        raise ValueError("terminal keys differ from frozen schema")
    p=msg["p_under"]
    if type(p) not in (float,int) or not math.isfinite(p) or not 0<=p<=1:
        raise ValueError("invalid branch probability")
    if msg["verdict"] not in ("under","over","undetermined") or msg["model"] not in ("single_sufficient","mismatch","undetermined"):
        raise ValueError("invalid verdict enum")
    return msg


def prefix(case,events):
    s=Session(case,events[0]["budget"],events[0]["case_id"])
    if s.start!=events[0]:
        raise ValueError("different opening")
    for req,resp in zip(events[1::2],events[2::2],strict=True):
        if req["type"]=="submit":
            break
        if s.exchange(req)!=resp:
            raise ValueError("different paid observation")
    return s


def row(s,oracle,valid=True):
    b=s.budget
    truth=s.case.truth
    cap=any(cost<=b and d>=3.29 and not truth["strict"] for cost,d,_ in oracle.values())
    actual=next(d>=3.29 and not truth["strict"] for names,(_,d,_) in oracle.items() if set(names)==set(s.history))
    observable=bool(truth["split_injected"] and any(cost<=b and model_d>=3.29 for cost,_,model_d in oracle.values()))
    result=dict(eligible=cap,sufficient=actual,valid=valid,true_under=truth["branch"]=="under",
                detectable=observable,injected=truth["split_injected"],cost=s.spent,actions=list(s.history),
                verdict=None,model=None,p=None,joint=False,prediction=None,rmse=None,cutoff=None,brier=None,
                correct_branch=False,dual=False,unique=False,early=False,wrong_purchase=False,priced_out_phase=False)
    if valid:
        mark=failures(s,oracle,truth)
        assert bool(mark["opening_capable"])==cap and bool(mark["observed_capable"])==actual
        spent=0
        lost_phase=False
        bought=set()
        def attainable(prefix):
            return not truth["strict"] and any(cost<=b and distance>=3.29 and prefix<=set(seq)
                                               for seq,(cost,distance,_) in oracle.items())
        for name in s.history:
            price=s.start["actions"][name]["cost"]
            if (name not in ("phase_near","phase_wing") and b-spent>=2 and b-spent-price<2
                    and attainable(bought) and not attainable(bought|{name})
                    and any(a in s.start["actions"] and a not in bought and attainable(bought|{a})
                            for a in ("phase_near","phase_wing"))):
                lost_phase=True
            bought.add(name)
            spent+=price
        inst=s.start["instrument"]
        cutoff=CONFIG["relative_rmse_cutoff"]*max(mark["separation"],CONFIG["field_scale_minimum"],
                     math.sqrt(CONFIG["field_noise_floor_multiplier"]*inst["power_sigma"]))
        result.update(verdict=mark["verdict"],model=mark["model_verdict"],p=mark["p_under"],
                      joint=mark["joint_success"],prediction=mark["prediction_pass"],rmse=mark["field_rmse"],
                      cutoff=cutoff,brier=mark["brier"],correct_branch=mark["branch_correct"],
                      dual=mark["abstained"],unique=not mark["abstained"],early=mark["premature_stop"],
                      wrong_purchase=mark["wrong_purchase"],priced_out_phase=lost_phase and mark["wrong_purchase"])
    unique=result["unique"]
    result.update(wrong_with_evidence=actual and unique and not result["correct_branch"],
                  abstain_with_evidence=actual and result["dual"],
                  unsupported_unique=not actual and unique,correct_dual=not actual and result["dual"],
                  missed_split=valid and observable and result["model"]!="mismatch",
                  false_split=valid and not truth["split_injected"] and result["model"]=="mismatch",
                  model_uncertain=valid and result["model"]=="undetermined",
                  field_fail=valid and not result["prediction"],protocol_fail=not valid)
    return result
