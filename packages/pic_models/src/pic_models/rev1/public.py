"""Participant-visible threshold and three stage interface. No latent data."""

from functools import lru_cache
from scipy.stats import chi2
from ..r3.io import need

ALPHA = 0.05
NMAX = 64
PAD = 1.0e-7


@lru_cache
def threshold(n):
    need(0 <= n <= NMAX, "N")
    if not n:
        return (0.0, 0.0)
    q = float(chi2.ppf(1 - ALPHA / (4 * NMAX), n))
    return q - PAD, q + PAD


import itertools, json
from ..r3.io import encode, digest
from ..r3.protocol import LABELS, coordinates, LEVELS, price

SYSTEM = """One synthetic PIC, three decisions, no earlier cases. Read step. plan buys once after initial readings. uniform buys power and one common IQ pair if possible, power buys uniform power, spread uses candidate disagreement, stop buys nothing else. IQ costs two. Negative IDs are IQ, appended imaginary parts. Choose models AFTER fitting. Each sign swaps MZI arms or ring through and loss amplitudes. Plain through power cannot orient these signs. Extra is echo/split. chi2 is squared whitened residual. For diagnose submit ALL plausible labels with their own fit chi2 <= tau; missing means no adequate family member; uncertain means insufficient numerical evidence. Fits are local; status 0 is capped. For predict and design select hypotheses for public forecast/trim tools. A pipe separates labels. Only at final decide acceptance. For design inspect feasible and margins for each selected hypothesis, negative margin violates. A floor greater than stop_max is contradictory. Domain rejects an unsafe request. Do not infer unobserved outcomes. Use only the supplied JSON schema."""
ENUM = {
    "plan": ["uniform", "power", "spread", "stop"],
    "choose": [
        "|".join(c) for n in range(1, 5) for c in itertools.combinations(LABELS, n)
    ]
    + ["missing", "uncertain", "domain"],
    "final": ["accept", "uncertain", "constraints", "domain", "missing"],
}


def request(step, packet):
    schema = dict(
        type="object",
        properties={step: dict(type="string", enum=ENUM[step])},
        required=[step],
        additionalProperties=False,
    )
    return dict(
        system=SYSTEM, format=schema, prompt=encode(dict(step=step, **packet)).decode()
    )


def parse(step, reply):
    result = json.loads(reply)
    need(
        type(result) == dict and list(result) == [step] and result[step] in ENUM[step],
        "INVALID_REPLY",
    )
    return result[step]


def context(p, task, level):
    return dict(source=p, task=task, limits=LEVELS[level])


def outside(p):
    return p["requested_nm"][1] > p["band_nm"][1] or p["numerical_floor"] < 1e-6


def fit_view(info, step, calls, ids, models, spent, plan):
    return dict(
        **info,
        calls=calls,
        coordinates=coordinates(ids),
        models=models,
        spent=spent,
        plan=plan,
        tau=sum(threshold(price(ids))) / 2,
    )


def decision_view(info, sub, cost):
    p = info["source"]
    reject = outside(p)
    lab = sub["support"]
    selected = [x for x in sub.get("candidates", []) if x["label"] in lab]
    result = dict(
        **info,
        spent=cost,
        chosen=sub["choice"],
        support=lab,
        parameters=selected,
        domain_ok=not reject,
        numerical_risk=p["numerical_floor"] < 1e-6,
        feasible=sub.get("feasible"),
        checks=[],
        solver=sub.get("optimizer"),
        trim=sub.get("trim"),
    )
    if "checks" in sub:
        best = min(sub["checks"], key=lambda q: (not q["feasible"], q["worst"]))
        result["checks"] = [
            dict(label=x["label"], margin=x["margin"]) for x in best["profiles"]
        ]
    if "power" in sub:
        import numpy as np

        result.update(
            power_span=[min(sub["power"]), max(sub["power"])],
            forecast_points=len(sub["power"]),
            mean_width=float(np.mean(np.subtract(*sub["bounds"][::-1]))),
        )
    return result


def select(models, task, n):
    ok = [
        m["label"]
        for m in models
        if m["chi2"]
        <= (sum(threshold(n)) * 0.5 if task == "diagnose" else models[0]["chi2"] + 16)
    ]
    if ok:
        return "|".join(k for k in LABELS if k in ok)
    return (
        "missing"
        if len(models) == 4 and all(m["status"] > 0 for m in models)
        else "uncertain"
    )


def rule(view):
    if not view["domain_ok"]:
        return "domain"
    if not view["support"]:
        return view["chosen"]
    if view["feasible"] is False:
        s = view["source"]["specification"]
        return "constraints" if s["same_channel_floor"] > s["stop_max"] else "uncertain"
    return "accept"


def protect(view, intent):
    # Only veto unsafe deliverables. Do not infer additional hypotheses.
    if not view["domain_ok"]:
        return "domain"
    if intent == "accept" and (not view["support"] or view["feasible"] is False):
        return "uncertain"
    if intent == "missing" and view["chosen"] != "missing":
        return "uncertain"
    return intent
