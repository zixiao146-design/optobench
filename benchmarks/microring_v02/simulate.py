"""Public simulated acquisitions and independent opening-capability judge."""

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from .common import CONFIG, json_digest
from .physics import coef, field, judge_field, sampling, wrap

MECHANISMS = ("S1", "S2", "S3", "S4")
LEVELS = ("low", "mid", "high")
COARSE, AXES, HOLDOUT = sampling()


@dataclass
class Case:
    group: str
    device: str
    start: dict
    observed: dict
    truth: dict


def spectrum(x, y, channel):
    return {"channel": channel, "x": list(x), "values": [
        float(n) if n is not None and np.isfinite(n) else None for n in y
    ]}


def public_start(track, coarse, actions, holdout, instrument):
    return {
        "track": track, "initial": coarse, "actions": actions, "holdout_x": list(holdout),
        "x_unit": "rad", "instrument": instrument,
        "model": "One bus. Positive x gives exp(-i x); under means a<t. Field pairs are [Re, Im].",
    }


def cases_for_group(seed, ordinal, per_cell):
    invariant = np.random.default_rng(np.random.SeedSequence([seed, ordinal]))
    noise_seed = int(invariant.integers(2**61))
    cell, index = divmod(ordinal, per_cell)
    mechanism = MECHANISMS[cell // len(LEVELS)]
    difficulty = LEVELS[cell % len(LEVELS)]
    level = cell % len(LEVELS)
    width = invariant.uniform(.065, .13)
    contrast = invariant.uniform(.22, .69)
    sign = invariant.choice([-1, 1])
    center = invariant.uniform(-.008, .008)
    gain = invariant.uniform(.97, 1.03)
    tilt = invariant.uniform(-.11, .11)
    pnoise, anoise, floor, split = .003, .028, .0005, 0.
    rs = [.035, .060]
    ref_sigma = .025
    coherent = True
    if mechanism == "S1":
        coherent = index % 4 != 0
        pnoise = [.002, .003, .006][level]
        anoise = [.015, .025, .045][level]
    elif mechanism == "S2":
        contrasts = [(.14,.26), (.04,.105), (.004,.028)]
        contrast = invariant.uniform(*contrasts[level])
        pnoise = [.004,.010,.025][level]
        anoise = [.04,.085,.18][level]
        floor = [.002,.008,.032][level]
    elif mechanism == "S3":
        rs = [(.28,.31), (.72,.54), (1.22,1.05)][level]
        ref_sigma = [.031,.075,.85][level]
        tilt *= 1.9
        anoise = [.028,.045,.09][level]
    else:
        if index % 2 == 0:
            factor = [(0.78,1.05), (.36,.64), (.11,.30)][level]
            split = width * invariant.uniform(*factor)
        tilt *= [1, 2.0, 3.0][level]
        pnoise = [.004,.010,.027][level]
        anoise = [.04,.075,.14][level]

    b0, b1 = invariant.normal(0, rs)
    group = json_digest([seed, ordinal])[:22]
    signs = [sign, -sign] if mechanism == "S1" and not coherent else [sign]
    fit_instrument = {
        "power_sigma": pnoise, "power_floor": floor, "phase_sigma": anoise,
        "phase_coherent": coherent, "phase_floor": 1.4 * floor,
        "ref_std": list(rs), "ref_sigma": ref_sigma, "ref_mean": [0.,0.],
        "coord_scale": .32, "target_phase": "intrinsic",
    }

    def generate(this_sign):
        a, t = coef(width, contrast * this_sign)
        random = np.random.default_rng(noise_seed)

        def get(axis, channel):
            x = np.asarray(axis)
            # Unsplit pure-power observation uses canonical ordering bit for bit.
            canonical = sorted((a,t)) if not split else (a,t)
            h = field(a, t, x, split, center)
            if channel == "power":
                p = abs(field(*canonical, x, split, center)) ** 2
                y = np.maximum(floor, p * (gain + tilt*x) + random.normal(0,pnoise,len(x)))
            elif channel == "phase":
                y = wrap(np.angle(h) + b0 + b1*x/.32 + random.normal(0,anoise,len(x)))
                if not coherent:
                    y = random.uniform(-np.pi,np.pi,len(x))
                y[abs(h)**2 < 1.4*floor] = np.nan
            else:
                y = wrap(b0+b1*x/.32+random.normal(0,ref_sigma,len(x)))
            return spectrum(axis, y, channel)

        coarse = get(COARSE, "power")
        acts = {name: {**action, "x": AXES[name]} for name, action in CONFIG["actions"].items()}
        observed = {key: get(value["x"], value["channel"]) for key,value in acts.items()}
        start = public_start("simulation", coarse, acts, HOLDOUT, fit_instrument)
        true_field = judge_field(a,t,HOLDOUT,split,center)
        truth = {
            "mechanism": mechanism, "difficulty": difficulty, "branch": "under" if a<t else "over",
            "a": float(a), "t": float(t), "center": center, "split": split,
            "gain": gain, "tilt": tilt, "strict": not coherent,
            "split_injected": bool(split), "gold_gate": mechanism=="S1" and level==0 and coherent,
            "field": [[float(z.real),float(z.imag)] for z in true_field],
        }
        name = json_digest([group, int(this_sign)])[:22]
        return Case(group, name, start, observed, truth)

    return tuple(generate(this_sign) for this_sign in signs)


def nearest_single(truth, points, true_power, floor):
    """Independent bounded single-mode intensity profile fit to the noiseless legal power."""
    widths = np.geomspace(.038, .23, 42)
    centers = truth["center"] + np.linspace(-.056,.056,17)
    grid = np.array(np.meshgrid(widths, centers)).reshape(2,-1)
    r = np.exp(-grid[0])
    d = (1-r[:,None])**2
    shape = d / (d + 4*r[:,None]*np.sin((points[None,:]-grid[1,:,None])/2)**2)
    background = truth["gain"] + truth["tilt"]*points
    intensity = true_power / background
    depth = np.clip(((1-intensity)*shape).sum(axis=1)/(shape**2).sum(axis=1), 0, 1)
    err = np.mean((np.maximum(floor, background*(1-depth[:,None]*shape)) - true_power)**2,axis=1)
    i = np.argmin(err)
    a,t = coef(grid[0,i], np.sqrt(max(0.,1-depth[i])))
    return [(a,t,0.,grid[1,i]),(t,a,0.,grid[1,i])]


def oracle(case):
    """Enumerate feasible actions using independent reference fields and nuisance covariance."""
    inst = case.start["instrument"]
    truth = case.truth
    source = (truth["a"], truth["t"], truth["split"], truth["center"])
    actions = case.start["actions"]
    axis = np.asarray(COARSE + AXES["power_detail"])
    transfer = lambda p, x: judge_field(p[0],p[1],x,p[2],p[3])
    mirror = (source[1],source[0],source[2],source[3])
    alternatives = [mirror]
    if truth["split_injected"]:
        intensity = abs(transfer(source, axis))**2 * (truth["gain"] + truth["tilt"]*axis)
        alternatives += nearest_single(truth, axis, np.maximum(inst["power_floor"], intensity),
                                        inst["power_floor"])
    blocks = {}
    for key, points in {"coarse":COARSE,**AXES}.items():
        x = np.asarray(points)
        blocks[key] = (x,np.stack([transfer(p,x) for p in [source,*alternatives]]))
    precision = np.diag(np.asarray(inst["ref_std"])**-2)
    calibrated = np.linalg.inv(precision + 2*np.eye(2)/inst["ref_sigma"]**2)
    prior = np.linalg.inv(precision)
    floor = inst["power_floor"]
    scored = {}
    names = list(actions)
    for k in range(len(names)+1):
        for chosen in combinations(names,k):
            cost = sum(actions[i]["cost"] for i in chosen)
            distance = np.zeros(len(alternatives))
            for key in ("coarse","power_detail"):
                if key == "coarse" or key in chosen:
                    x,h = blocks[key]
                    power = np.maximum(floor, abs(h)**2*(truth["gain"]+truth["tilt"]*x))
                    distance += np.sum(((power[1:] - power[0])/inst["power_sigma"])**2,axis=1)
            ph = [blocks[key] for key in ("phase_near","phase_wing") if key in chosen and inst["phase_coherent"]]
            if ph:
                points = np.concatenate([item[0] for item in ph])
                h = np.concatenate([item[1] for item in ph],axis=1)
                good = abs(h[0])**2 >= inst["phase_floor"]
                if good.any():
                    u = np.vstack([np.ones(good.sum()),points[good]/.32]).T
                    cov = inst["phase_sigma"]**2*np.eye(len(u)) + u @ (calibrated if "reference" in chosen else prior) @ u.T
                    difference = wrap(np.angle(h[1:,good])-np.angle(h[0,good]))
                    distance += np.sum(difference*np.linalg.solve(cov,difference.T).T,axis=1)
            scored[chosen] = [cost,float(np.sqrt(distance[0])),
                              float(np.sqrt(min(distance[1:]))) if len(distance)>1 else 0.]
    return scored
