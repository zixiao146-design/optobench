"""Embed real held-out samples and all formal decision rows. No remote resources."""

from pathlib import Path
import csv, json
import numpy as np
from pic_models.r3.io import read, encode, atomic

a = Path("artifacts/pic_core_r3")


def csvs(name):
    return list(csv.DictReader((a / "plots" / name).open()))


spectra = []
for path in sorted((a / "arrays").glob("*/*.json.gz")):
    r = read(path)
    t = r["tracks"]["B"]
    ids = np.searchsorted(r["ix"], t["test"])
    x = np.array(r["x"])[ids]
    y = np.array(r["y"])[ids]
    pred = t["pred"]
    # Min/max per horizontal bin retains narrow dips.
    bins = np.array_split(np.arange(len(x)), 350)
    sl = np.unique(
        [
            i
            for b in bins
            for i in (
                b[y[b].argmin()],
                b[y[b].argmax()],
                b[np.argmin(np.asarray(pred["B1"])[b])],
            )
        ]
    )
    b = t["runs"]["B1"]["best"]["card"]
    curves = [x, y, pred["A0"], pred["B1"], np.subtract(pred["B1"], y)]
    spectra.append(
        dict(
            id=r["base"]["id"],
            role=r["base"]["role"],
            family=b["kind"],
            ng=b["ng"],
            N=len(y),
            status=r["base"]["state"],
            metrics=[float(np.sqrt(np.mean((y - pred[k]) ** 2))) for k in ["A0", "B1"]],
            curves=[np.round(np.asarray(v)[sl], 4) for v in curves],
        )
    )
episodes = []
for v in csvs("episodes.csv"):
    episodes.append(
        [
            v[k]
            for k in (
                "key",
                "actor",
                "kind",
                "domain",
                "task",
                "level",
                "state",
                "group",
                "repeat",
                "support",
                "reference_set" if "reference_set" in v else "reason",
                "measurements",
                "forward",
                "gradients",
                "samples",
                "rmse",
                "worst",
                "plan",
            )
        ]
    )
stats = csvs("summary.csv")
evidence = {}
replies = {}
for x in episodes:
    r = read(a / "formal/shards" / (x[0] + ".gz"))
    s = r["score"]
    d = r.get("client", {}).get("sub", {})
    if x[1] == "local":
        replies[x[0]] = [response for key, _, response in r["calls"] if key == "model"]
    if x[4] == "design" and "checks" in d:
        choice = min(d["checks"], key=lambda it: (not it["feasible"], it["worst"]))
        evidence[x[0]] = dict(
            trim=choice["trim"],
            slacks={pr["label"]: pr["margin"] for pr in choice["profiles"]},
        )
    if "independent" in s:
        evidence[x[0]] = [
            round(d["trim"], 6),
            {k: round(v, 5) for k, v in s["independent"]["fine"]["metric"].items()},
            s["independent"]["fine"]["tests"],
        ]
    elif "reference_set" in s:
        evidence[x[0]] = s["reference_set"]
net = read(a / "circuits/network.json.gz")
example = next(t for t in net["spectra"] if t["kind"] == "ring")
specs = [
    {k: t[k] for k in ("kind", "method", "trim", "check", "worst")}
    for t in net["designs"]
]
data = dict(
    replies=replies,
    spectra=spectra,
    episodes=episodes,
    stats=stats,
    traces=evidence,
    designs=specs,
    ctrl=read(a / "plots/totals.json")["design"],
)
template = Path(__file__).with_name("viewer.html").read_text()
atomic(
    a / "index.html",
    template.replace("/*DATA*/", encode(data).decode().replace("</", "<\\/")).encode(),
)
