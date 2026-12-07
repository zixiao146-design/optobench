"""Public-only numerical participants. No judge or dataset imports."""

from dataclasses import dataclass
import hashlib
import math
import random

import numpy as np
from scipy.optimize import least_squares
from scipy.special import logsumexp

from .common import CONFIG, encode
from .physics import coef, field, wrap

METHODS = ("initial", "random", "fixed", "eig", "joint", "menu", "fixed_single", "scrambled")
FULL = "all"
PHASE = ("phase_near", "phase_wing")
FIXED = (*PHASE[:1], "reference", PHASE[1], "power_detail")


@dataclass(frozen=True)
class Candidate:
    branch: str
    split: float
    params: tuple
    log_weight: float

    def response(self, x):
        width, contrast, center, gain, tilt = self.params
        a,t = coef(width, contrast if self.branch == "under" else -contrast)
        return field(a,t,x,self.split,center), gain + tilt*np.asarray(x)

    def predict_power(self, x):
        fields, envelope = self.response(x)
        return abs(fields)**2 * envelope


def fit(start):
    initial = start["initial"]
    x = np.asarray(initial["x"], float)
    y = np.asarray(initial["values"], float)
    floor = start["instrument"]["power_floor"]
    noise = start["instrument"]["power_sigma"]
    center = max(-.045, min(.045,float(x[np.argmin(y)])))
    upper = max(.72, min(1.23,float(np.percentile(y,90))))
    depth = np.clip(float(np.min(y))/upper, .0008,.82)
    wb = [.02,.0005,-.065,.60,-.90]
    wt = [.32,.95,.065,1.50,.90]
    seed = (.085,float(np.sqrt(depth)),center,upper,0.)

    def solve(branch, split, guess):
        lo, hi = (wb+[0.], wt+[.17]) if split else (wb,wt)

        def residual(params):
            candidate = Candidate(branch,params[5] if split else 0.,tuple(params[:5]),0.)
            power = np.maximum(floor,candidate.predict_power(x))
            return (power-y)/noise

        opt = least_squares(residual,guess,bounds=(lo,hi),max_nfev=85,ftol=2e-5,xtol=2e-5)
        return Candidate(branch,float(opt.x[5]) if split else 0.,tuple(opt.x[:5]),
                         float(-opt.cost - (math.log(len(x))/2 if split else 0.)))

    single = solve("under",False,seed)
    over = Candidate("over",0.,single.params,single.log_weight)
    g,c,z,v,s = single.params
    split_seed = (min(.20,max(.029,g*.65)),c,z,v,s,min(.10,max(.028,g*.65)))
    return [single,over,solve("under",True,split_seed),solve("over",True,split_seed)]


def design(x, scale):
    return np.column_stack([np.ones(len(x)),np.asarray(x)/scale])


def entropy(weights):
    positive = np.asarray(weights) > 0
    return -float(np.sum(weights[positive]*np.log2(weights[positive])))


def aggregate(weights, joint):
    if joint:
        return weights
    return np.array([weights[0]+weights[2], weights[1]+weights[3]])


def normalize(logw):
    return np.exp(logw-logsumexp(logw))


def available(start, history, remaining):
    return [a for a,m in start["actions"].items() if a not in history and m["cost"] <= remaining]


class Estimator:
    def __init__(self,start, fits=None):
        self.start = start
        self.fits = fit(start) if fits is None else fits
        self.inst = start["instrument"]
        self.base = np.array([p.log_weight for p in self.fits])
        self.actions = self.start["actions"]
        self.cache = {}
        self.forecast = {
            name: self._features(action["channel"],action["x"])
            for name,action in self.actions.items()
        }
        hold = self.start["holdout_x"]
        self.hold_fields = np.stack([p.response(hold)[0] for p in self.fits])
        self.hold_power = self._features("power",hold)

    def _features(self, channel, x):
        if channel == "power":
            return np.stack([np.maximum(self.inst["power_floor"],p.predict_power(x)) for p in self.fits])
        if channel == "phase":
            return np.stack([np.angle(p.response(x)[0]) for p in self.fits])
        return np.zeros((4,len(x)))

    def posterior(self,history):
        key = tuple((k,tuple(v["values"])) for k,v in sorted(history.items()))
        if key not in self.cache:
            self.cache[key] = self._posterior(history)
        return self.cache[key]

    def _posterior(self,history):
        inst = self.inst
        mean = np.asarray(inst["ref_mean"],float)
        cov = np.diag(np.asarray(inst["ref_std"],float)**2)
        ref = history.get("reference")
        if ref:
            u = design(ref["x"],inst["coord_scale"])
            measured = np.asarray(ref["values"],float)
            cov_new = np.linalg.inv(np.linalg.inv(cov)+u.T@u/inst["ref_sigma"]**2)
            mean = mean + cov_new@u.T@wrap(measured-u@mean)/inst["ref_sigma"]**2
            cov = cov_new
        weight = self.base.copy()
        power = history.get("power_detail")
        if power:
            difference = (self.forecast["power_detail"]-power["values"])/inst["power_sigma"]
            weight -= .5*np.sum(difference**2,axis=1)
        phases = [k for k in PHASE if k in history and inst["phase_coherent"]]
        if phases:
            x = np.concatenate([history[k]["x"] for k in phases])
            y = np.concatenate([np.asarray(history[k]["values"],float) for k in phases])
            good = np.isfinite(y)
            if good.any():
                u = design(x[good],inst["coord_scale"])
                sigma = inst["phase_sigma"]
                v = sigma**2*np.eye(len(u)) + u@cov@u.T
                means = np.concatenate([self.forecast[k] for k in phases],axis=1)[:,good]
                resid = wrap(y[good]-u@mean-means)
                weight -= .5*np.sum(resid*np.linalg.solve(v,resid.T).T,axis=1)
        weights = normalize(weight)
        if not inst["phase_coherent"]:
            weights[:2] = weights[:2].mean()
            weights[2:] = weights[2:].mean()
        return weights,mean,cov

    def forecast_message(self, action, state):
        weights,mean,_ = state
        values = self.forecast[action].copy()
        spec = self.actions[action]
        if spec["channel"] in ("phase","reference"):
            values = wrap(values+design(spec["x"],self.inst["coord_scale"])@mean)
        if spec["channel"] == "phase" and not self.inst["phase_coherent"]:
            values[:] = 0
        under = 0 if weights[0] >= weights[2] else 2
        over = 1 if weights[1] >= weights[3] else 3
        hold_u = design(self.start["holdout_x"],self.inst["coord_scale"])
        holds = {}
        for branch,k in (("under",under),("over",over)):
            angle = np.angle(self.hold_fields[k])
            if self.inst["target_phase"] == "observed":
                angle = wrap(angle + hold_u @ mean)
            holds[branch] = {"power":self.hold_power[k].tolist(),"phase":angle.tolist()}
        return {
            "type":"measure","action":action,"p_under":.5 if not self.inst["phase_coherent"] else float(np.clip(weights[0]+weights[2],0,1)),
            "expected":{"under":values[under].tolist(),"over":values[over].tolist()},
            "holdout_expected":holds,
        }

    def final(self,history,spent,single_only=False):
        weights,mean,_ = self.posterior(history)
        if single_only:
            weights = np.array([*weights[:2],0.,0.])
            if weights.sum() == 0:
                weights = normalize(self.base[:2]).tolist()+[0.,0.]
                weights = np.asarray(weights)
            weights = weights / weights.sum()
        p = .5 if not self.inst["phase_coherent"] else float(np.clip(weights[0]+weights[2],0,1))
        pm = float(np.clip(weights[2]+weights[3],0,1))
        cut = CONFIG["verdict_probability"]
        verdict = "under" if p >= cut else "over" if p <= 1-cut else "undetermined"
        k = int(np.argmax(weights))
        h = self.hold_fields[k]
        angle = np.angle(h)
        if self.inst["target_phase"] == "observed":
            angle = wrap(angle + design(self.start["holdout_x"],self.inst["coord_scale"]) @ mean)
        return {
            "type":"submit","verdict":verdict,"p_under":p,
            "model":"mismatch" if pm >= CONFIG["split_probability"] else "single_sufficient",
            "cost":spent,"power":self.hold_power[k].tolist(),"phase":angle.tolist(),
            "field":[[float(z.real),float(z.imag)] for z in h],
        }

    def gain(self,action,weights,cov,include_model):
        """Mixture entropy by fixed Gaussian quadrature in the predictive subspace."""
        spec = self.actions[action]
        channel = spec["channel"]
        if channel == "reference" or (channel == "phase" and not self.inst["phase_coherent"]):
            return 0.0
        means = self.forecast[action]
        if channel == "phase":
            difference = wrap(means[:,None,:]-means[None,:,:])
            u = design(spec["x"], self.inst["coord_scale"])
            vv = self.inst["phase_sigma"]**2*np.eye(len(u))+u@cov@u.T
            chol = np.linalg.cholesky(vv)
            distance = np.linalg.solve(chol,difference.reshape(-1,len(u)).T).T.reshape(difference.shape)
        else:
            distance = (means[:,None,:]-means[None,:,:])/self.inst["power_sigma"]
        # Only components along inter-candidate mean differences affect log odds.
        # Use a symmetric three-node Gaussian rule along the dominant one-dimensional axis.
        matrix = distance.reshape(16,-1)
        u,s,_ = np.linalg.svd(matrix,full_matrices=False)
        projection = (u[:,0]*s[0]).reshape(4,4)
        d2 = np.sum(distance**2,axis=2)
        entropy_before = entropy(aggregate(weights,include_model))
        entropy_after = 0.
        prior = np.log(np.maximum(weights,1e-300))
        for point,w in ((0.,2/3),(-np.sqrt(3),1/6),(np.sqrt(3),1/6)):
            post = np.exp((ls := prior[None,:]-.5*d2-point*projection)-logsumexp(ls,axis=1,keepdims=True))
            entropy_after += w*sum(pi*entropy(aggregate(p,include_model)) for pi,p in zip(weights,post))
        return max(0.,entropy_before-entropy_after)

    def choose(self,method,history,remaining,step):
        legal = available(self.start,history,remaining)
        if method=="initial" or not legal:
            return None
        if method=="random":
            basis = [self.start["initial"]["values"],remaining,step]
            rng = random.Random(hashlib.sha256(encode(basis).encode()).digest())
            return rng.choice([None,*legal])
        if method=="menu":
            return next((k for k in ("power_detail","reference",*PHASE) if k in legal),None)
        if method==FULL:
            return legal[0]
        weights,mean,cov = self.posterior(history)
        if method in ("fixed","fixed_single"):
            p = weights[0]+weights[2]
            if max(p,1-p) >= CONFIG["verdict_probability"] or not self.inst["phase_coherent"]:
                return None
            return next((k for k in FIXED if k in legal),None)
        aware = method in ("joint","scrambled")
        scores = {
            k: self.gain(k,weights,cov,aware)/self.actions[k]["cost"] for k in legal
        }
        if aware and "reference" in legal and not ("phase_near" in history or "phase_wing" in history):
            updated = np.linalg.inv(np.linalg.inv(cov)+2*np.eye(2)/self.inst["ref_sigma"]**2)
            path = [
                self.gain(key,weights,updated,True)/(1+self.actions[key]["cost"])
                for key in PHASE if key in legal and self.actions[key]["cost"]+1 <= remaining
            ]
            if path:
                scores["reference"] = max(path)
        best = max(scores,key=scores.get)
        return best if scores[best] > .008 else None


def scrambled_history(history):
    return {
        key: {**datum, "values": datum["values"][1:]+datum["values"][:1]}
        for key,datum in history.items()
    }
