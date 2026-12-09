"""Public transcript validation and replay against immutable judge-side frames."""
from benchmarks.microring_v02.common import encode
from benchmarks.microring_v02.protocol import Session as V02, values_ok
from .settings import PROTOCOL


class Session(V02):
    def __init__(self,case,budget,uid=None,journal=None):
        if type(budget) is not int or budget not in range(5):
            raise ValueError("budget must be an integer from 0 through 4")
        super().__init__(case,budget,uid)
        self.start["protocol"]=PROTOCOL
        self.commitment=None
        self.journal=journal
        if journal:
            journal.write(encode(self.start)+"\n")

    def _exchange(self,msg):
        if isinstance(msg,dict) and msg.get("type")=="commit":
            path=msg.get("order")
            if (self.commitment is not None or self.history or self.stopped or not isinstance(path,list)
                    or not all(isinstance(a,str) and a in self.start["actions"] for a in path)
                    or len(set(path))!=len(path) or sum(self.start["actions"][a]["cost"] for a in path)>self.budget):
                return {"type":"error","code":"invalid_commitment","remaining":self.budget-self.spent}
            self.commitment=tuple(path)
            return {"type":"committed","order":path}
        if isinstance(msg,dict) and msg.get("type")=="measure" and self.commitment is not None:
            a=msg.get("action")
            if not isinstance(a,str) or a not in self.history and self.commitment[len(self.history):len(self.history)+1]!=(a,):
                return {"type":"error","code":"order_mismatch","remaining":self.budget-self.spent}
        if isinstance(msg,dict) and msg.get("type")=="submit":
            alts=msg.get("alternatives")
            if alts is not None and not (msg.get("verdict")=="undetermined" and isinstance(alts,dict)
                and alts.keys()=={"under","over"} and all(isinstance(arr,list) and len(arr)==len(self.start["holdout_x"])
                and all(values_ok(z,2) for z in arr) for arr in alts.values())):
                return {"type":"error","code":"invalid_alternatives","remaining":self.budget-self.spent}
            if msg.get("evidence",sorted(self.history))!=sorted(self.history):
                return {"type":"error","code":"invalid_evidence","remaining":self.budget-self.spent}
        return super()._exchange(msg)


def replay(case,events):
    if not events or len(events)%2!=1:
        raise ValueError("incomplete transcript")
    start=events[0]
    s=Session(case,start["budget"],start["case_id"])
    if encode(s.start)!=encode(start):
        raise ValueError("opening does not match binding")
    for req,resp in zip(events[1::2],events[2::2],strict=True):
        if s.answer is not None or encode(s.exchange(req))!=encode(resp):
            raise ValueError("replay diverged")
    if s.answer is None:
        raise ValueError("missing final submission")
    return s


def perform(case,budget,method,fitter,orders,uid):
    s=Session(case,budget,uid)
    history={}
    opening=list(fitter.plan({},budget)[0]) if method in ("eig","opening","opening_preset") else []
    if method in ("opening","opening_preset"):
        if s.exchange({"type":"commit","order":opening})["type"]!="committed":
            raise RuntimeError("opening plan rejected")
    if method in ("fixed","preset","cheap","cheap_preset"):
        kind="cheap" if method.startswith("cheap") else "best"
        path=orders[str(budget)][kind]
    elif method.startswith("probe:"):
        path=method[6:].split(",") if method[6:] else []
    elif method=="near":
        path=["phase_near"]
    elif method in ("opening","opening_preset"):
        path=opening
    else:
        path=[]
    preset=method.startswith("probe:") or method in ("fixed","preset","cheap","cheap_preset","near","opening","opening_preset")
    for step in range(len(s.start["actions"])):
        left=budget-s.spent
        legal=[a for a,v in s.start["actions"].items() if a not in history and v["cost"]<=left]
        if not legal or method in ("initial","always_dual"):
            break
        if method in ("fixed","cheap","opening","eig","expert") and fitter.stop(history):
            break
        if preset:
            action=next((a for a in path if a in legal),None)
        elif method=="eig":
            sequence,_=fitter.plan(history,left)
            action=next(iter(sequence),None)
        else:
            order=("power_detail","reference","phase_near","phase_wing") if method=="menu" else (
                "phase_near","reference","phase_wing","power_detail")
            action=next((a for a in order if a in legal),None)
        if not action:
            break
        result=s.exchange(fitter.request(action,history))
        if result["type"]!="observation":
            raise RuntimeError(result)
        history[action]=result["data"]
    s.exchange({"type":"stop"})
    answer=fitter.answer(history,s.spent,"dual" if method=="always_dual" else "new")
    if s.exchange(answer)["type"]!="accepted":
        raise RuntimeError("numeric final rejected")
    return s, opening
