"""R3 competitors. Only public observations or their fitted, serializable summaries enter here."""

from functools import lru_cache
import hashlib
import math
import random

import numpy as np
from scipy.special import expit

from evaluations.microring_observability_r2.reader import CFG
from evaluations.microring_evidence_controls.rules import features, decide
from evaluations.microring_real_chips.observations import morphology

from .fitting import TEST, FAMILIES, fields, fit, inputs, response

B6_MARGIN = 3.0
ACTIONS = ("fit", "residual", "compare")


def direction(obs):
    if obs["phase"] not in ("shared", "known") or obs["field"] is None:
        return "both", 0.5
    z = complex(*obs["field"])
    if obs["phase"] == "shared":
        if obs["reference"] is None or abs(complex(*obs["reference"])) < 1e-10:
            return "both", 0.5
        r = complex(*obs["reference"])
        z *= r.conjugate() / abs(r)
    sigma = float(obs["field_sigma"])
    if not math.isfinite(sigma) or sigma <= 0 or not math.isfinite(z.real):
        raise ValueError("Invalid field measurement")
    branch = "both" if abs(z.real) < 2 * sigma else "under" if z.real > 0 else "over"
    return branch, float(expit(2 * z.real / sigma))


def r1_decision(table):
    view = dict(
        start=dict(instrument=dict(phase_coherent=False)), paid={}, supplement=table
    )
    result = decide(features(view, CFG["exponent"], CFG["cv_weight"]), "Rold", CFG)
    return {"single_sufficient": "yes", "mismatch": "no", "undetermined": "unknown"}[
        result["model"]
    ]


def answer(shape, adequate, mechanisms, branch, p, width, center):
    return dict(
        shape=shape,
        adequate=adequate,
        mechanisms=list(mechanisms),
        branch=branch,
        p=p,
        width=None if width is None else float(width),
        center=None if center is None else float(center),
    )


def public_evidence(obs, fits):
    x, y, sigma = inputs(obs)
    loc = np.clip(int(np.argmin(y)), 1, len(x) - 2) + np.array([-1, 0, 1])
    data = {}
    for family in FAMILIES:
        row = fits[family]
        p = row["par"]
        pred = response(family, p, x[loc], obs["resolution"], obs["response"])[0]
        data[family] = dict(
            n=len(x),
            k=row["k"],
            positions=x[loc].round(7).tolist(),
            pred=pred.round(6).tolist(),
            residual=(y[loc] - pred).round(6).tolist(),
            chi2=round(row["chi2"], 4),
            bic=round(row["bic"], 4),
            wrms=round(math.sqrt(row["chi2"] / len(x)), 5),
            sigma=round(sigma, 7),
            width=round(p[0], 7),
            center=round(p[2], 7),
        )
    return data


def retain(fits):
    lowest = min(fits[f]["bic"] for f in FAMILIES)
    return [f for f in FAMILIES if fits[f]["bic"] <= lowest + B6_MARGIN]


def evaluate(obs):
    x, y, _ = inputs(obs)
    legacy, fits = fit(obs)
    arms = {}
    shape = morphology(x, y)["two_valleys"]
    if shape is not None:
        shape = bool(shape)
    seed = hashlib.sha256(
        b"R3 random v1" + x.astype("<f8").tobytes() + y.astype("<f8").tobytes()
    ).digest()
    rng = random.Random(seed)
    p = rng.random()
    arms["B0"] = answer(
        bool(rng.randrange(2)),
        rng.choice(("yes", "no", "unknown")),
        [rng.choice(FAMILIES)],
        "under" if p > 0.5 else "over",
        p,
        rng.uniform(0.005, 0.1),
        rng.uniform(-0.08, 0.08),
    )
    j = int(np.argmin(y))
    level = (y[j] + np.percentile(y, 85)) * 0.5
    left = np.flatnonzero(y[:j] >= level)
    right = np.flatnonzero(y[j:] >= level) + j
    width = 0.5 * (x[right[0]] - x[left[-1]]) if len(left) and len(right) else None
    arms["B1"] = answer(
        shape,
        "unknown" if shape is None else "no" if shape else "yes",
        [] if shape is None else ["split" if shape else "single"],
        "both",
        0.5,
        width,
        x[j],
    )
    arms["B2"] = answer(None, r1_decision(legacy), [], "both", 0.5, None, None)
    ordinary = fits["ordinary"]
    ordinary_gain = (
        ordinary["single"]["chi2"] - ordinary["split"]["chi2"] - math.log(len(x))
    )
    gain = fits["single"]["bic"] - fits["split"]["bic"]
    best = min(FAMILIES, key=lambda f: fits[f]["bic"])
    retained = retain(fits)
    branch, probability = direction(obs)
    for name, candidates, chosen in [
        ("B3", ordinary, ["split" if ordinary_gain > 10 else "single"]),
        ("B4", fits, ["split" if gain > 10 else "single"]),
        ("B5", fits, [best]),
        ("B6", fits, retained),
    ]:
        single = "single" in chosen
        adequate = "no" if not single else "yes" if len(chosen) == 1 else "unknown"
        implied = "single" if single else chosen[0] if len(chosen) == 1 else best
        par = candidates[implied]["par"]
        arms[name] = answer(
            shape,
            adequate,
            chosen,
            branch if single else "na",
            probability if single else 0.5,
            par[0],
            par[2],
        )
    return dict(
        arms=arms, legacy=legacy, evidence=public_evidence(obs, fits), fits=fits
    )


@lru_cache(maxsize=128)
def _predict(family, params, resolution, kind):
    power = response(family, params, TEST, resolution, kind)[0]
    if family != "single":
        return power, fields(family, params, TEST)[0], None
    under = fields(family, params, TEST)[0]
    swapped = list(params)
    swapped[1] *= -1
    return power, under, fields(family, swapped, TEST)[0]


def predict(obs, pack, answer):
    fits = pack["fits"]
    choices = answer.get("mechanisms") or (
        ["single"]
        if answer["adequate"] == "yes"
        else ["split", "neighbor"]
        if answer["adequate"] == "no"
        else list(FAMILIES)
    )
    if not set(choices) <= set(FAMILIES):
        raise ValueError("Unknown mechanism")
    powers = []
    complex_fields = []
    for family in sorted(set(choices)):
        pw, h, over = _predict(
            family, tuple(fits[family]["par"]), obs["resolution"], obs["response"]
        )
        powers.append(pw)
        if family == "single":
            if answer["branch"] == "over":
                h = over
            elif answer["branch"] != "under":
                h = 0.5 * (h + over)
        complex_fields.append(h)
    phasor = np.mean(complex_fields, axis=0)
    return dict(
        power=np.mean(powers, axis=0).tolist(),
        complex=np.column_stack([phasor.real, phasor.imag]).tolist(),
    )


def tool(obs, pack, action):
    if action not in ACTIONS:
        raise ValueError("Unknown tool")
    x, y, sigma = inputs(obs)
    fits = pack["fits"]
    if action == "compare":
        comparison = {}
        for a, b in (
            ("single", "split"),
            ("single", "neighbor"),
            ("split", "neighbor"),
        ):
            comparison[a + "-" + b] = {
                k: round(fits[a][k] - fits[b][k], 5) for k in ("chi2", "bic")
            }
        return comparison
    data = {}
    for family in FAMILIES:
        row = fits[family]
        p = row["par"]
        if action == "fit":
            names = ["width", "contrast", "center", "gain", "tilt"] + (
                ["g"]
                if family == "split"
                else ["width2", "contrast2", "center2"]
                if family == "neighbor"
                else []
            )
            if family == "single":
                names[1] = "abs_contrast"
            data[family] = {n: round(v, 7) for n, v in zip(names, p, strict=True)}
            data[family]["converged"] = row["converged"]
        else:
            pred = response(family, p, x, obs["resolution"], obs["response"])[0]
            delta = (y - pred) / sigma
            selected = np.argsort(-abs(delta), kind="stable")[:5]
            data[family] = dict(
                x=x[selected].round(7).tolist(),
                residual_sigma=delta[selected].round(3).tolist(),
                mean_sigma=round(float(delta.mean()), 4),
            )
    return data
