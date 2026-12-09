"""External JSONL client for a calibrated spectrum or a power-only symmetry fixture."""
import cmath
import json
import math
import sys
from microring_v02 import fit,ring,send,wrap  # Public standard-library numerical helpers.


def main():
    start=json.loads(sys.stdin.readline())
    a,t,gain=fit(start["initial"])
    h={b:[ring(u,v,x) for x in start["holdout_x"]] for b,u,v in (("under",a,t),("over",t,a))}
    pred={b:{"phase":[cmath.phase(z) for z in arr],"power":[gain*abs(z)**2 for z in arr]} for b,arr in h.items()}
    inst=start["instrument"]
    p=.5
    spent=0
    evidence=[]
    near=start["actions"]["phase_near"]
    if inst["phase_coherent"] and inst["reference_link"] in ("known","static_linear") and near["cost"]<=start["budget"]:
        forecasts={b:[cmath.phase(ring(u,v,x)) for x in near["x"]] for b,u,v in (("under",a,t),("over",t,a))}
        obs=send({"type":"measure","action":"phase_near","expected":forecasts,"p_under":p,"holdout_expected":pred})
        if obs["type"]!="observation":
            raise ValueError(obs)
        evidence=["phase_near"]
        spent=obs["spent"]
        sigma=inst["phase_sigma"]+inst["ref_std"][0]
        err={b:sum((wrap(y-v)/sigma)**2 for y,v in zip(obs["data"]["values"],arr) if y is not None)
             for b,arr in forecasts.items()}
        p=1/(1+math.exp(max(-700,min(700,(err["under"]-err["over"])/2))))
    send({"type":"stop"})
    verdict="under" if p>=.95 else "over" if p<=.05 else "undetermined"
    nominated="under" if p>=.5 else "over"
    fields={b:[[z.real,z.imag] for z in arr] for b,arr in h.items()}
    msg={"type":"submit","cost":spent,"p_under":p,"verdict":verdict,"evidence":evidence,
         "model":"single_sufficient",**pred[nominated],"field":fields[nominated]}
    if verdict=="undetermined":
        msg["alternatives"]=fields
    if send(msg)["type"]!="accepted":
        raise ValueError("rejected submission")


if __name__=="__main__":
    main()
