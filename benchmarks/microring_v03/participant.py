"""Public numerical participant. All decisions use start and purchased observations."""
from functools import lru_cache
import math
import numpy as np
from scipy.special import expit, logsumexp, xlogy
from benchmarks.microring_v02.methods import Estimator, Candidate, design, normalize
from benchmarks.microring_v02.physics import wrap
from .settings import ACTIONS, COST, sequences

DEFAULT = {"temperature":1.,"threshold":.95,"power_margin":1.}


def confidence(p):
    return max(p,1-p)


def decision(p,cut):
    return "under" if p>=cut else "over" if p<=1-cut else "undetermined"


@lru_cache(maxsize=None)
def nodes(n):
    z,w = np.polynomial.hermite.hermgauss(n)
    return z*np.sqrt(2),w/np.sqrt(np.pi)


def information(p,d2,n):
    """Binary predictive MI, integrating future log likelihood ratios in bits."""
    if min(p,1-p)<1e-12 or d2<1e-12:
        return 0.
    entropy = -(xlogy(p,p)+xlogy(1-p,1-p))/np.log(2)
    if d2>220:
        return float(entropy)
    z,w = nodes(n)
    odds = math.log(p/(1-p))
    post = expit(odds+z*np.sqrt(d2)+np.array([[.5],[-.5]])*d2)
    ent = -(xlogy(post,post)+xlogy(1-post,1-post))/np.log(2)
    return float(max(0,entropy-np.array([p,1-p])@ent@w))


class Fitter(Estimator):
    def __init__(self,start,rule=DEFAULT):
        self.scalar = start["instrument"]["aperture"]=="locked_scalar"
        self.failed = False
        try:
            super().__init__(start)
        except (ValueError,RuntimeError,FloatingPointError,np.linalg.LinAlgError):
            self.failed = True
            fallback = [Candidate(b,0.,(.09,.1,0.,1.,0.),0.) for b in ("under","over")]*2
            super().__init__(start,fallback)
        if self.scalar:
            self.base[2:] = -1e20
            self.forecast["phase_near"] = np.array([[np.angle(p.response([p.params[2]])[0][0])]
                                                     for p in self.fits])
        self.rule = rule
        self.dist_cache = {}
        self.plan_cache = {}
        self.final_cache = {}
        self.req_cache = {}

    def _posterior(self,h):
        if not self.scalar:
            return super()._posterior(h)
        weight = self.base.copy()
        if "power_detail" in h:
            diff = (self.forecast["power_detail"]-h["power_detail"]["values"])/self.inst["power_sigma"]
            weight -= .5*np.sum(diff**2,axis=1)
        # A scalar single-mode power profile is exactly mirror symmetric.
        weight[1] = weight[0]
        link = self.inst["reference_link"]
        ref = h.get("reference",{}).get("values",[None])[0]
        near = h.get("phase_near",{}).get("values",[None])[0]
        offset = ref if link=="shared" and ref is not None else 0.
        if near is not None and (link=="known" or (link=="shared" and ref is not None)):
            sigma = self.inst["phase_sigma"] if link=="known" else np.hypot(self.inst["phase_sigma"],self.inst["ref_sigma"])
            resid = wrap(near-offset-self.forecast["phase_near"][:,0])
            # Sum periodic images of the normal for the shared-frame marginal.
            periods = np.arange(-2,3)*2*np.pi
            weight += logsumexp(-.5*((resid[:,None]+periods)/sigma)**2,axis=1)
        return normalize(weight-weight.max()),np.array([offset,0.]),np.zeros((2,2))

    def raw(self,h):
        w = self.posterior(h)[0]
        return .5 if not self.inst["phase_coherent"] else float(np.clip(w[0]+w[2],0,1))

    def calibrated(self,h,rule=None):
        rule = self.rule if rule is None else rule
        p = self.raw(h)
        if self.failed or p==.5:
            return .5
        p = np.clip(p,1e-14,1-1e-14)
        odds = math.log(p/(1-p))
        # Poorly determined depth makes the fitted mirror separation unreliable.
        # The lower bound on contrast uses only the measured power noise/floor.
        c = self.fits[0].params[1]
        depth = c*c
        margin = rule["power_margin"]*(self.inst["power_floor"]+self.inst["power_sigma"])
        factor = max(0.,1-margin/max(depth,1e-12))
        return float(expit(odds*factor/rule["temperature"]))

    def stop(self,h):
        return self.failed or not self.inst["phase_coherent"] or confidence(self.raw(h))>=.95

    def request(self,a,h):
        key = (a,frozenset(h))
        if key not in self.req_cache:
            msg = self.forecast_message(a,self.posterior(h))
            if self.scalar and self.inst["reference_link"]!="known":
                if (a=="reference" and "phase_near" not in h or
                    a=="phase_near" and "reference" not in h or self.inst["reference_link"]=="independent"):
                    msg["phase_interval_rad"] = [-math.pi,math.pi]
                elif a=="reference":
                    y=h["phase_near"]["values"][0]
                    if y is not None:
                        msg["expected"]={b:[float(wrap(y-v))] for b,v in zip(("under","over"),self.forecast["phase_near"][:2,0])}
            self.req_cache[key] = msg
        return self.req_cache[key]

    def answer(self,h,spent,terminal="new"):
        key=(frozenset(h),spent,terminal)
        if key not in self.final_cache:
            answer = super().final(h,spent)
            w = self.posterior(h)[0]
            raw = self.raw(h)
            p = self.calibrated(h) if terminal=="new" else raw
            cut = self.rule["threshold"] if terminal=="new" else .95
            if terminal=="dual" or self.failed:
                p=.5
            answer.update(p_under=p,verdict=decision(p,cut),evidence=sorted(h),fit_failed=self.failed)
            if answer["verdict"]=="undetermined":
                answer["alternatives"] = {
                    b:np.column_stack((self.hold_fields[i].real,self.hold_fields[i].imag)).tolist()
                    for b,i in (("under",0 if w[0]>=w[2] else 2),("over",1 if w[1]>=w[3] else 3))}
            self.final_cache[key]=answer
        return self.final_cache[key]

    def distance2(self,selected,under,over,h):
        selected=frozenset(selected)
        observed_mask=tuple((a,tuple(v is not None for v in h[a]["values"])) for a in sorted(h)
                            if a in selected and a.startswith("phase"))
        key=(selected,under,over,observed_mask)
        if key in self.dist_cache:
            return self.dist_cache[key]
        inst=self.inst
        value=0.
        if "power_detail" in selected:
            diff=self.forecast["power_detail"][under]-self.forecast["power_detail"][over]
            value=float(np.sum((diff/inst["power_sigma"])**2))
        phase=[a for a in ACTIONS if a in selected and a.startswith("phase")]
        if inst["phase_coherent"] and phase:
            if self.scalar:
                link=inst["reference_link"]
                if link=="known" or (link=="shared" and "reference" in selected):
                    delta=wrap(self.forecast["phase_near"][under,0]-self.forecast["phase_near"][over,0])
                    var=inst["phase_sigma"]**2+(inst["ref_sigma"]**2 if link=="shared" else 0.)
                    if "phase_near" not in h or h["phase_near"]["values"][0] is not None:
                        value+=float(delta**2/var)
            else:
                x=np.concatenate([self.actions[a]["x"] for a in phase])
                delta=np.concatenate([wrap(self.forecast[a][under]-self.forecast[a][over]) for a in phase])
                masks=[]
                for a in phase:
                    pts=self.actions[a]["x"]
                    if a in h:
                        masks.extend(v is not None for v in h[a]["values"])
                    else:
                        pred=abs(self.fits[under].response(pts)[0])**2
                        masks.extend(pred>=inst["phase_floor"])
                if any(masks):
                    u=design(x[masks],inst["coord_scale"])
                    var=np.diag(np.square(inst["ref_std"]))
                    if "reference" in selected:
                        r=design(self.actions["reference"]["x"],inst["coord_scale"])
                        var=np.linalg.inv(np.linalg.inv(var)+r.T@r/inst["ref_sigma"]**2)
                    cov=inst["phase_sigma"]**2*np.eye(len(u))+u@var@u.T
                    d=delta[masks]
                    value+=float(d@np.linalg.solve(cov,d))
        self.dist_cache[key]=value
        return value

    def plan(self,h,budget,n=17):
        key=(frozenset(h),budget,n)
        if key in self.plan_cache:
            return self.plan_cache[key]
        weights=self.posterior(h)[0]
        under=0 if weights[0]>=weights[2] else 2
        over=1 if weights[1]>=weights[3] else 3
        p=self.raw(h)
        old=self.distance2(h,under,over,h)
        gains={frozenset():0.}
        def utility(path):
            subset=frozenset(path)
            if subset not in gains:
                total=self.distance2(subset.union(h),under,over,h)
                gains[subset]=information(p,max(0.,total-old),n)
            return gains[subset]-.008*sum(COST[a] for a in path)
        choices=[s for s in sequences(budget) if all(a in self.actions and a not in h for a in s)]
        # Earlier useful prefixes break ties for order inside an equivalent set.
        def rank(s):
            return (round(utility(s),11),tuple(round(utility(s[:k]),11) for k in range(1,len(s))))
        best=max(choices,key=rank)
        self.plan_cache[key]=(best,utility(best))
        return self.plan_cache[key]
