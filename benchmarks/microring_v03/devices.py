"""Judge-side fixtures. Each purchase reads an immutable instrument frame."""
import itertools
import numpy as np
from scipy.special import ndtr, ndtri
from benchmarks.microring_v02.common import json_digest
from benchmarks.microring_v02.physics import coef, field, judge_field, wrap
from benchmarks.microring_v02.simulate import (Case, COARSE, AXES, HOLDOUT, cases_for_group,
                                               oracle as spectral_oracle, public_start, spectrum)
from .settings import ACTIONS, COST, LEVELS, gid


def devices(seed,cell,index):
    mech,level,mode = cell
    group = gid(seed,cell,index)
    key = int(group[:15],16)
    if mode == "spectrum":
        ordinal = (3*(int(mech[1])-1)+LEVELS.index(level))*2048+index
        cases = cases_for_group(key,ordinal,2048)
        for case in cases:
            case.group = group
            case.start["instrument"].update(aperture="local_spectrum",reference_link="static_linear",
                                            reacquisition="cached_frame")
        return cases
    rng = np.random.default_rng(key)
    width, contrast = rng.uniform(.065,.13), rng.uniform(.22,.69)
    a,t = coef(width,contrast)
    gain,tilt = rng.uniform(.97,1.03),rng.uniform(-.11,.11)
    sigma = (.028,.045,.09)[LEVELS.index(level)]
    ref_sigma = (.031,.075,.85)[LEVELS.index(level)]
    # Draw branch orientation independently of the absolute uniform phase.
    a,t = (a,t) if rng.integers(2) else (t,a)
    bias, other = rng.uniform(-np.pi,np.pi,2)
    near_error, ref_error = rng.normal(0,[sigma,ref_sigma])
    inst = dict(power_sigma=.003,power_floor=.0005,phase_sigma=sigma,phase_floor=.0007,
                phase_coherent=True,ref_sigma=ref_sigma,ref_std=[0.,0.],ref_mean=[0.,0.],
                coord_scale=.32,target_phase="intrinsic",aperture="locked_scalar",
                reference_link=mode,reacquisition="cached_frame")
    actions = {k:{"x":AXES[k] if k=="power_detail" else [0.],
                  "cost":COST[k],"channel":{"power_detail":"power","phase_near":"phase","reference":"reference"}[k]}
               for k in ("power_detail","phase_near","reference")}
    def power(x):
        x = np.asarray(x)
        clean = abs(field(*sorted((a,t)),x))**2 * (gain+tilt*x)
        return spectrum(x,np.maximum(inst["power_floor"], clean+rng.normal(0,.003,len(x))),"power")
    start = public_start("simulation",power(COARSE),actions,HOLDOUT,inst)
    detail = power(AXES["power_detail"])
    first_phase = float(np.angle(field(a,t,0)))
    result = []
    for j,(u,v) in enumerate(((a,t),(t,a))):
        angle = float(np.angle(field(u,v,0)))
        y = wrap((angle if mode=="known" else first_phase+bias)+near_error)
        b_ref = 0. if mode=="known" else bias+j*np.pi if mode=="shared" else other
        r = wrap(b_ref+ref_error)
        h = judge_field(u,v,HOLDOUT)
        obs = {"power_detail":detail,"phase_near":spectrum([0.],[y if abs(field(u,v,0))**2>=inst["phase_floor"] else None],"phase"),
               "reference":spectrum([0.],[r],"reference")}
        truth = dict(mechanism=mech,difficulty=level,branch="under" if u<v else "over",
                     a=float(u),t=float(v),split=0.,center=0.,gain=gain,tilt=tilt,
                     strict=False,split_injected=False,gold_gate=False,
                     field=np.column_stack((h.real,h.imag)).tolist())
        result.append(Case(group,json_digest([group,j,"item"])[:22],start,obs,truth))
    return result


def wrapped_error(sigma):
    """Bayes error of antipodal wrapped normals under equal class priors."""
    return 2*sum(ndtr(-(.5+2*k)*np.pi/sigma)-ndtr(-(1.5+2*k)*np.pi/sigma) for k in range(4))


def scalar_distance(inst,selected):
    if "phase_near" not in selected:
        return 0.
    link = inst["reference_link"]
    if link=="known":
        sigma = inst["phase_sigma"]
    elif link=="shared" and "reference" in selected:
        sigma = np.hypot(inst["phase_sigma"],inst["ref_sigma"])
    else:
        return 0.
    return -2*ndtri(max(1e-300,wrapped_error(sigma)))


def capabilities(case):
    inst = case.start["instrument"]
    if inst["aperture"]=="local_spectrum":
        return spectral_oracle(case)
    eligible = abs(judge_field(case.truth["a"],case.truth["t"],0.))**2 >= inst["phase_floor"]
    names = list(case.start["actions"])
    return {s:[sum(COST[k] for k in s),float(scalar_distance(inst,s)) if eligible else 0.,0.]
            for n in range(len(names)+1) for s in itertools.combinations(names,n)}


def reference_checks():
    h = field(.8,.9,0.)
    opposite = judge_field(.9,.8,0.)
    assert abs(h-5/14)<1e-12 and abs(opposite+5/14)<1e-12
    r1,r2=1.,np.exp(1j*np.pi)
    y1,y2=r1*h,r2*opposite
    assert abs(y1-y2)<1e-12 and abs(y1/r1-5/14)<1e-12 and abs(y2/r2+5/14)<1e-12
    assert abs(field(.9,.9,0.))==0
    # Marginal likelihood on the circle. For means separated by pi the optimal
    # decision region is a half-circle, including all its wrapped copies.
    checks = []
    for sigma in (.04,.10,np.hypot(.09,.85)):
        errors = []
        for n in (2048,8192):
            x = ((np.arange(n)+.5)/n*2-1)*np.pi
            density = sum(np.exp(-.5*((x+k*2*np.pi)/sigma)**2) for k in (-2,-1,0,1,2))
            errors.append(float(density[abs(x)>np.pi/2].sum()/density.sum()))
        analytic = wrapped_error(sigma)
        assert abs(errors[-1]-analytic)<1e-6
        checks.append({"sigma":sigma,"grid_error":errors,"analytic_bayes_error":float(analytic)})
    return {"ratio_under":float(h.real),"ratio_over":float(opposite.real),"identical_scalar":True,
            "critical_phase_eligible":False,"unknown_single_bayes_error":.5,"circle_check":checks}
