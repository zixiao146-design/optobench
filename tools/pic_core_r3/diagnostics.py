"""Secondary paired summaries. Uses only the locked outcome tables and paid observations."""

import csv
from collections import Counter
from pathlib import Path
import numpy as np
from pic_models.r3.io import read, save, table

a = Path("artifacts/pic_core_r3")


def data(f):
    return list(csv.DictReader((a / f).open()))


rows = data("plots/episodes.csv")
main = [r for r in rows if r["level"] == "main" and r["repeat"] == "0"]
out = {}
for m in ["F0", "F1", "F2", "F3", "local"]:
    sub = [r for r in main if r["actor"] == m]
    out[m] = {
        "tasks": dict(Counter(r["task"] for r in sub if r["success"] == "True")),
        "loss": dict(
            Counter(
                (r["task"] + "-" + r["kind"] + "-" + r["domain"])
                for r in sub
                if r["success"] == "False"
            )
        ),
    }
    out[m]["tasks_total"] = dict(Counter(r["task"] for r in sub))
same = [r for r in main if r["actor"] == "F1" and r["task"] == "predict" and r["rmse"]]
other = {r["group"]: r for r in main if r["actor"] == "F3" and r["task"] == "predict"}
rng = np.random.default_rng(31007)
draws = np.zeros(10000)
loss = []
for k in sorted({(r["kind"], r["domain"]) for r in same}):
    diff = [
        float(other[x["group"]]["rmse"]) - float(x["rmse"])
        for x in same
        if (x["kind"], x["domain"]) == k
    ]
    loss += diff
    draws += rng.choice(diff, (10000, len(diff))).sum(1) / len(same)
out["posthoc_prediction"] = dict(
    groups=len(loss),
    estimate=np.mean(loss),
    ci=np.quantile(draws, [0.025, 0.975]),
    improved=int(sum(x < 0 for x in loss)),
)
arms = {}
robust = data("plots/design.csv")
for method in ["point", "set", "nominal"]:
    batch = [r for r in robust if r["method"] == method]
    arms[method] = {r["group"]: r for r in batch}
out["set_vs_point"] = dict(
    Counter(
        (
            "both"
            if p["success"] == "True" and arms["set"][k]["success"] == "True"
            else "point_only"
            if p["success"] == "True"
            else "set_only"
            if arms["set"][k]["success"] == "True"
            else "neither"
        )
        for k, p in arms["point"].items()
    )
)
out["reactive_failures"] = []
for r in main:
    if r["actor"] != "F2" or r["task"] != "diagnose" or r["success"] == "True":
        continue
    s = read(a / "formal/shards" / (r["key"] + ".gz"))
    out["reactive_failures"].append(
        [
            r["key"],
            r["measurements"],
            s["score"]["reference_set"],
            s["client"]["sub"]["support"],
            s["client"]["sub"]["reason"],
        ]
    )
out["sensitivity"] = {}
for group in ["mzi", "ring"]:
    hist = data("real/holdout/devices.csv")
    base = {
        k["id"]: k for k in hist if k["family"] == group and k["state"] == "SPECTRUM"
    }
    t = [r for r in data("plots/sensitivity.csv") if r["id"] in base]
    out["sensitivity"][group] = {
        w: dict(
            median_dip_depth=np.median(
                [float(r["depth_db"]) for r in t if r["win"] == w and r["depth_db"]]
            ),
            centers=sum(int(r["n"]) for r in t if r["win"] == w),
            retained=sum(bool(r["reg_GHz"]) for r in t if r["win"] == w),
            endpoint_shift_GHz=np.median(
                [
                    abs(float(r["mean_GHz"]) - float(r["reg_GHz"]))
                    for r in t
                    if r["win"] == w and r["reg_GHz"]
                ]
            ),
        )
        for w in ("1", "21", "41", "61")
    }
    out["sensitivity"][group]["within"] = sum(
        r["in_set"] == "True"
        for r in hist
        if r["id"] in base and r["method"] == "B2" and r["track"] == "A"
    )
save(a / "plots/diagnostics.json", out)
print(out["posthoc_prediction"], out["set_vs_point"])
print(out["sensitivity"])
print(out["reactive_failures"][:2])
