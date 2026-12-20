"""Participant-visible threshold and three stage interface. No latent data."""

from functools import lru_cache
from scipy.stats import chi2
from ..r3.io import need

ALPHA = 0.05
NMAX = 64
PAD = 1.0e-7


BRACKETS = [
    (0.0, 0.0),
    (13.875651091385993, 13.875651291385992),
    (17.08181933606665, 17.081819536066654),
    (19.705851417394708, 19.70585161739471),
    (22.05632052248376, 22.05632072248376),
    (24.239007791569065, 24.239007991569068),
    (26.30505893892189, 26.30505913892189),
    (28.283841878314142, 28.283842078314144),
    (30.194084164491468, 30.19408436449147),
    (32.04860702250405, 32.04860722250405),
    (33.856651004408334, 33.85665120440834),
    (35.625140640797014, 35.625140840797016),
    (37.3594261023716, 37.3594263023716),
    (39.063744371834055, 39.06374457183406),
    (40.741519732359194, 40.741519932359196),
    (42.39556719295085, 42.39556739295085),
    (44.02823466666333, 44.02823486666333),
    (45.64150506261494, 45.64150526261494),
    (47.23707131288599, 47.23707151288599),
    (48.81639262967018, 48.816392829670185),
    (50.3807374383828, 50.380737638382804),
    (51.93121665660332, 51.93121685660332),
    (53.468809849756994, 53.468810049756996),
    (54.99438604511104, 54.994386245111045),
    (56.50872048138855, 56.50872068138855),
    (58.012508224994654, 58.01250842499466),
    (59.50637534163143, 59.506375541631435),
    (60.990888139836414, 60.99088833983642),
    (62.466560878636386, 62.46656107863639),
    (63.93386224049737, 63.93386244049737),
    (65.39322080328816, 65.39322100328815),
    (66.84502969438151, 66.8450298943815),
    (68.28965057166297, 68.28965077166296),
    (69.72741704684884, 69.72741724684883),
    (71.1586376438185, 71.15863784381848),
    (72.58359836697312, 72.58359856697311),
    (74.00256494072626, 74.00256514072625),
    (75.415784770221, 75.41578497022098),
    (76.82348866458628, 76.82348886458627),
    (78.2258923569934, 78.22589255699339),
    (79.62319785007612, 79.62319805007611),
    (81.01559461064929, 81.01559481064928),
    (82.40326063387232, 82.40326083387231),
    (83.78636339389782, 83.7863635938978),
    (85.16506069547293, 85.16506089547292),
    (86.53950143883229, 86.53950163883228),
    (87.90982630844171, 87.9098265084417),
    (89.27616839466597, 89.27616859466596),
    (90.63865375618106, 90.63865395618105),
    (91.99740192989606, 91.99740212989605),
    (93.35252639425558, 93.35252659425556),
    (94.70413499103104, 94.70413519103103),
    (96.05233031006233, 96.05233051006232),
    (97.3972100408527, 97.39721024085269),
    (98.73886729444489, 98.73886749444488),
    (100.07739089859376, 100.07739109859375),
    (101.41286566889606, 101.41286586889605),
    (102.74537265822929, 102.74537285822927),
    (104.0749893865856, 104.07498958658559),
    (105.40179005315281, 105.4017902531528),
    (106.72584573229025, 106.72584593229024),
    (108.04722455487124, 108.04722475487122),
    (109.36599187630694, 109.36599207630692),
    (110.68221043242774, 110.68221063242773),
    (111.995940484278, 111.99594068427798),
]


@lru_cache
def threshold(n):
    need(0 <= n <= NMAX, "N")
    if not n:
        return (0.0, 0.0)
    q = float(chi2.ppf(1 - ALPHA / (4 * NMAX), n))
    lo, hi = BRACKETS[n]
    need(lo < q < hi, "THRESHOLD")
    return lo, hi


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
