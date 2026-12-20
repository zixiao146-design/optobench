"""Single-file, local WebKit viewer. No server or external assets."""

from pathlib import Path
import csv
import numpy as np
from pic_models.rev1 import A, OLD
from pic_models.r3.io import read, encode, atomic


def rows(path):
    with (A / path).open() as f:
        return list(csv.DictReader(f))


pack = dict(
    summary=rows("results/summary.csv"),
    paired=rows("results/paired.csv"),
    guard=rows("analysis/guard.csv"),
    traces={},
    spectra={},
    networks={},
    examples={},
    all=read(A / "results/totals.json"),
)
for v in rows("results/episodes.csv"):
    k = v["key"]
    rec = read(A / "formal/shards" / (k + ".gz"))
    b = rec.get("client", {})
    s = b.get("sub", {})
    ref = rec["score"].get("reference", {})
    views = b.get("views", [])
    pack["traces"][k] = [
        v["actor"],
        v["kind"],
        v["domain"],
        v["task"],
        v["level"],
        v["repeat"],
        v["state"],
        v["measured"],
        v["forward"],
        v["gradient"],
        v["plan"],
        v["choice"],
        v["intent"],
        v["protected"],
        v["group"],
        [
            ref.get("threshold"),
            {
                name: [w["state"], w["L"], w["U"], w["work"]["boxes"]]
                for name, w in ref.get("refs", {}).items()
            },
        ],
        views[-1]["packet"].get("checks", []) if views else [],
        v["rmse"],
        v["reach"],
        s.get("trim"),
        v["feasible"],
    ]
for k, v in read(A / "controls/nine.json").items():
    row = next(
        x for x in read(A / "audit/diagnosis_counterexamples.json") if x["key"] == k
    )
    pack["examples"][k] = [
        row["fixed_parameter_distances"]["extra-"],
        row["profiles"][0]["whitened_distance"],
        v["refs"]["extra-"]["U"],
    ]
for v in rows("retrospective_baselines/devices.csv"):
    k = v["id"]
    if k in pack["spectra"]:
        continue
    data = read(OLD / "arrays/holdout" / (k + ".json.gz"))
    measured = np.asarray(data["y"])
    nm = np.asarray(data["x"])
    pick = np.searchsorted(data["ix"], data["tracks"]["B"]["test"])
    train = np.searchsorted(data["ix"], data["tracks"]["B"]["train"])
    cuts = np.array_split(np.arange(len(pick)), 390)
    index = sorted(
        {int(t[g(measured[pick[t]])]) for t in cuts for g in (np.argmin, np.argmax)}
    )

    def short(a):
        return np.round(np.array(a)[index], 4)

    models = {}
    for q in rows("retrospective_baselines/devices.csv"):
        if q["id"] == k:
            m = q["method"]
            w = read(A / "retrospective_baselines/traces" / (k + "-" + m + ".gz"))
            models[m] = [float(q["rmse"]), q["status"], short(w["pred"])]
    pack["spectra"][k] = [
        short(nm[pick]),
        short(measured[pick]),
        models,
        np.round(nm[train], 5),
        np.round(measured[train], 4),
    ]
for case in rows("cascade/cascade.csv"):
    d = A / "cascade" / case["group"] / case["case"]
    c = read(d / "candidate.json.gz")
    pack["networks"][case["group"] + " " + case["case"]] = [
        read(d / "spec.json")["spec"],
        read(d / "verification.json"),
        [[x["u"], x["margin"]] for x in c["trace"][:33]],
        c["forward"],
    ]
template = Path(__file__).with_name("viewer.html").read_text()
atomic(
    A / "index.html",
    template.replace(
        "__DATA__", encode(pack).decode().replace("<", "\\u003c")
    ).encode(),
)
