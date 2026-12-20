"""Development diagnostics, including constructive failures of the fixed-state test."""

from pic_models.rev1.certificate import *
from pic_models.rev1 import A, OLD
from pic_models.r3.judge import synth, measurements
from pic_models.r3.io import read, save, table, need
from pic_models.r3.protocol import INIT, DOMAINS, FAMILIES
from pic_models.r3.solver import fixed_plan
import time, sys
from pathlib import Path
from collections import Counter

b = Path(sys.argv[1])
b.mkdir(parents=True, exist_ok=False)
t = time.perf_counter()
cal = read(OLD / "real/preflight/calibration.json")


def check(p, ids, y):
    a = assess(p, ids, y)
    for label, r in a["refs"].items():
        im = Image(p, label, ids, y)
        z = np.array(r["witness"])
        v = im.center(z)
        need(v @ v <= r["U"] and r["L"] <= v @ v, "WITNESS")
    return a


old = {}
for item in read(A / "audit/diagnosis_counterexamples.json"):
    r = read(OLD / "formal/shards" / (item["key"] + ".gz"))
    v = check(r["public"], item["ids"], item["observed_values"])
    need("extra-" in v["confirmed"], "COMPENSATION")
    old[item["key"]] = v
save(b / "nine.json", old)
print("nine", Counter(tuple(r["confirmed"]) for r in old.values()), flush=True)
results = {}
summary = []
for k in FAMILIES:
    for s in DOMAINS:
        for i in range(8):
            group = digest(["OB-PIC-3.1-control", k, s, i])[:20]
            p, h = synth(dict(kind=k, group=group, domain=s, index=i | 1), cal)
            n = [8, 16, 32, 64][i % 4]
            ids = INIT + (fixed_plan(p, n) if n > 8 else [])
            y = measurements(p, h, ids)
            a = check(p, ids, y)
            ct, ot = a["confirmed"], a["outer"]
            if s != "S3":
                need(h["label"] in ot, "TRUTH_LOST")
            if s == "S2":
                need(set(ot) >= {"plain+", "plain-"}, "EXCHANGE")
            results[group] = dict(ids=ids, y=y, p=p, a=a)
            summary.append(
                dict(
                    group=group,
                    kind=k,
                    domain=s,
                    n=n,
                    resolved=a["resolved"],
                    truth=h["label"],
                    confirmed=ct,
                    outer=ot,
                    boxes=max(x["work"]["boxes"] for x in a["refs"].values()),
                )
            )
            if len(summary) % 8 == 0:
                print(
                    len(summary),
                    round(time.perf_counter() - t, 3),
                    summary[-1],
                    flush=True,
                )
table(b / "sessions.csv", summary)
save(b / "controls.gz", results)
print(
    "unresolved",
    [(q["kind"], q["domain"], q["n"]) for q in summary if not q["resolved"]],
)
need(
    all(
        any(
            x["domain"] == "S1"
            and x["kind"] == k
            and len(x["outer"]) == 1
            and x["resolved"]
            for x in summary
        )
        for k in FAMILIES
    ),
    "IQ",
)
v = assess(p, [], [])
need(len(v["confirmed"]) == 4, "EMPTY")
ex = assess(p, ids, [2.0] * len(y))
need(ex["resolved"] and not ex["outer"], "MISSPECIFICATION")
limit = assess(p, ids, [2.0] * len(y), cap=0)
need(not limit["resolved"] and len(limit["outer"]) == 4, "LIMIT")
# Common deterministic observations at one legal parameter plus exact threshold-sized residual.
ids = INIT
x = coordinates(ids)
z = np.array(p["box"]).mean(axis=0)
vals = abs(wave(p, z, "plain+", x, stress=False)) ** 2
# At minimum feasible power use a residual pointing out of the entire feasible set.
j = ids.index(min(ids, key=lambda q: abs(coordinates([q])[0])))
z[0] = 0.0
z[2] = p["box"][0][2]
vals = abs(wave(p, z, "plain+", x, stress=False)) ** 2
vals[j] -= SIG * np.sqrt(np.mean(threshold(len(ids))))
boundary = resolve(p, "plain+", ids, vals, cap=1)
need(boundary["state"] == UN, "BORDER")
save(
    b / "special.json",
    dict(
        empty=v,
        inadequate=ex,
        exhausted=limit,
        border=boundary,
        elapsed=time.perf_counter() - t,
    ),
)

# Verify all frozen brackets by positive lower-gamma series. No scipy.stats in this check.
import mpmath as mp
from pic_models.rev1.public import NMAX, ALPHA

checks = []
with mp.workdps(85):
    for n in range(1, 65):
        l, h = threshold(n)
        target = 1 - mp.mpf(1) / 5120

        def cdf(x):
            a = mp.mpf(n) / 2
            return mp.gammainc(a, 0, mp.mpf(x) / 2, regularized=True)

        dl = target - cdf(l)
        du = cdf(h) - target
        need(min(dl, du) > mp.mpf("1e-16"), "QUANTILE")
        checks.append(dict(n=n, lo=l, hi=h, left=float(dl), right=float(du)))
table(b / "thresholds.csv", checks)
# Center and random sub-box tests against the independent complex participant formula.
from pic_models.r3.solver import response

rng = np.random.default_rng(3101)
checks = 0
for row in results.values():
    p = row["p"]
    ids = row["ids"]
    m = np.array(ids) < 0
    lo, hi = np.array(p["box"])
    for lab in LABELS:
        z = rng.uniform(lo, hi, (12, 3))
        u = rng.random((12, 1)) ** 5
        u[0] = 0
        l, h = Image(p, lab, ids, row["y"]).bounds(z - u * (z - lo), z + u * (hi - z))
        for i, point in enumerate(z):
            v, c = response(p, point, lab, coordinates(ids))
            val = np.where(m, c.real, abs(v) ** 2)
            val = np.r_[val, c.imag[m]]
            need(np.all((l[i] <= val) & (val <= h[i])), "INTERVAL")
            checks += 1
save(
    b / "report.json",
    dict(
        box_images=checks,
        n=64,
        completed=sum(q["resolved"] for q in summary),
        old=len(old),
        iq_unique=sum(
            q["domain"] == "S1" and len(q["outer"]) == 1 and q["resolved"]
            for q in summary
        ),
        power_ambiguous=sum(
            q["domain"] == "S2" and len(q["confirmed"]) >= 2 for q in summary
        ),
        thresholds=64,
        cap=CAP,
        elapsed=time.perf_counter() - t,
    ),
)
