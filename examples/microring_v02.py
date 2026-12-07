"""OptoBench v0.2 standard-library participant. Choose phase mode or initial-only."""

import cmath
import json
import math
import sys


def send(obj):
    print(json.dumps(obj,allow_nan=False),flush=True)
    return json.loads(sys.stdin.readline())


def ring(a,t,x):
    z=cmath.exp(-1j*x)
    return (t-a*z)/(1-a*t*z)


def wrap(x):
    return (x+math.pi)%(2*math.pi)-math.pi


def fit(scan):
    x=scan["x"]
    y=scan["values"]
    edge=[v for u,v in zip(x,y) if abs(u)>.255]
    norm=sum(edge)/len(edge)
    profile=[4*math.sin(u/2)**2 for u in x]
    best=None
    for k in range(1,350):
        r=.79+.19*k/350
        width=(1-r)**2
        shape=[width/(width+r*u) for u in profile]
        depth=sum(s*(1-v/norm) for s,v in zip(shape,y))/sum(s*s for s in shape)
        depth=max(0.,min(1.,depth))
        err=sum((norm*(1-depth*s)-v)**2 for s,v in zip(shape,y))
        if best is None or err<best[0]:
            best=err,r,depth
    _,r,d=best
    gap=(1-r)*math.sqrt(1-d)
    a=(math.sqrt(gap**2+4*r)-gap)/2
    return a,a+gap,norm


def main():
    start=json.loads(sys.stdin.readline())
    a,t,gain=fit(start["initial"])
    points=start["holdout_x"]
    predictions={
        k:[ring(u,v,x) for x in points]
        for k,(u,v) in {"under":(a,t),"over":(t,a)}.items()
    }
    states={
        k:{"power":[gain*abs(h)**2 for h in pred],"phase":[cmath.phase(h) for h in pred]}
        for k,pred in predictions.items()
    }
    p=.5
    spent=0
    action=start["actions"].get("phase_near")
    if ("initial" not in sys.argv[1:] and action and start["budget"]>=action["cost"]
            and start["instrument"]["phase_coherent"]):
        expected={k:[cmath.phase(ring(u,v,x)) for x in action["x"]]
                  for k,(u,v) in {"under":(a,t),"over":(t,a)}.items()}
        response=send({"type":"measure","action":"phase_near","p_under":p,"expected":expected,
                       "holdout_expected":states})
        spent=response["spent"]
        values=response["data"]["values"]
        sig=start["instrument"]["phase_sigma"]+start["instrument"]["ref_std"][0]
        costs={k:sum((wrap(i-j)/sig)**2 for i,j in zip(values,v) if i is not None)
               for k,v in expected.items()}
        odds=(costs["over"]-costs["under"])/2
        p=1/(1+math.exp(-min(700.,max(-700.,odds))))
    branch="under" if p>=.5 else "over"
    answer="under" if p>=.95 else "over" if p<=.05 else "undetermined"
    send({"type":"stop"})
    final=send({"type":"submit","p_under":p,"verdict":answer,"model":"single_sufficient","cost":spent,
                **states[branch],"field":[[v.real,v.imag] for v in predictions[branch]]})
    return 0 if final["type"]=="accepted" else 1


if __name__=="__main__":
    raise SystemExit(main())
