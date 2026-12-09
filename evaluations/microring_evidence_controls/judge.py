"""Judge-side projected separation to the nearest single mode on actually acquired coordinates."""
import numpy as np
from scipy.linalg import solve_triangular
from scipy.optimize import least_squares,differential_evolution
from benchmarks.microring_v02.physics import judge_field,coef,single,wrap

LOW=[.02,.0005,-.065,.6,-.9]
HIGH=[.32,.95,.065,1.5,.9]


def visible_distance(case,session,independent=False):
    truth=case.truth
    if not truth["split_injected"]:
        return 0.
    inst=session.start["instrument"]
    powers=[session.start["initial"]]+[v for v in session.history.values() if v["channel"]=="power"]
    def points(obs):
        return np.concatenate([np.array(v["x"])[np.isfinite(np.asarray(v["values"],float))] for v in obs]) if obs else np.array([])
    xp=points(powers)
    xa=points([v for v in session.history.values() if v["channel"]=="phase" and inst["phase_coherent"]])
    source=(truth["a"],truth["t"])
    def field(x):
        return judge_field(*source,x,truth["split"],truth["center"])
    gold=np.maximum(inst["power_floor"],abs(field(xp))**2*(truth["gain"]+truth["tilt"]*xp))
    angle=np.angle(field(xa))
    if len(xa):
        u=np.column_stack([np.ones(len(xa)),xa/inst["coord_scale"]])
        cov=np.diag(np.square(inst["ref_std"]))
        if "reference" in session.history:
            xr=points([session.history["reference"]])
            design=np.column_stack([np.ones(len(xr)),xr/inst["coord_scale"]])
            cov=np.linalg.inv(np.linalg.inv(cov)+design.T@design/inst["ref_sigma"]**2)
        chol=np.linalg.cholesky(inst["phase_sigma"]**2*np.eye(len(xa))+u@cov@u.T)
    def residual(z,sign):
        w,c,center,gain,tilt=z
        a,t=coef(w,sign*c)
        def response(x):
            if independent:
                return single(a,t,x-center)
            co=np.cos(x-center);si=np.sin(x-center);prod=a*t
            den=(1-prod*co)**2+(prod*si)**2
            return ((t-a*co)*(1-prod*co)+a*si*prod*si+1j*a*(1-t*t)*si)/den
        dp=(np.maximum(inst["power_floor"],abs(response(xp))**2*(gain+tilt*xp))-gold)/inst["power_sigma"]
        if not len(xa):
            return dp
        da=solve_triangular(chol,wrap(np.angle(response(xa))-angle),lower=True)
        return np.r_[dp,da]
    best=float("inf")
    for sign in (1,-1) if len(xa) else (1,):
        anchors=[[.07,.13,-.012,1.,0.],[.13,.5,.015,1.,0.],[.09,.32,0.,1.,0.]]
        if independent:
            def loss(z):
                d=residual(z,sign)
                return float(d@d)
            initial=differential_evolution(loss,list(zip(LOW,HIGH)),seed=6045,popsize=6,maxiter=48,polish=False).x
            anchors=[initial,[.18,.65,-.025,.94,.12],[.05,.075,.025,1.05,-.15]]
        for initial in anchors:
            fit=least_squares(residual,initial,args=(sign,),bounds=(LOW,HIGH),max_nfev=100,
                              ftol=1e-9,xtol=1e-9)
            best=min(best,float(np.linalg.norm(fit.fun)))
    return best


def truth_flags(case,session,oracle,visible):
    history=set(session.history)
    budget=session.budget
    purchased=next(v for a,v in oracle.items() if set(a)==history)
    possible=max(v[2] for v in oracle.values() if v[0]<=budget)
    return {"budget_split":bool(case.truth["split_injected"] and possible>=3.29),
            "visible_split":bool(case.truth["split_injected"] and visible>=3.29),
            "injected":bool(case.truth["split_injected"]),"strict":bool(case.truth["strict"]),
            "budget_model_distance":float(possible),
            "visible_model_distance":float(visible),"purchased_v03_model_distance":float(purchased[2]),
            "observed_branch_distance":float(purchased[1]),"sufficient":bool(not case.truth["strict"] and purchased[1]>=3.29),
            "eligible":bool(not case.truth["strict"] and any(c<=budget and d>=3.29 for c,d,_ in oracle.values())),
            "true_under":case.truth["branch"]=="under"}
