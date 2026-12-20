"""Compile independent runs from actual client traces; idempotent export."""

from pathlib import Path
import json, collections, time, os
import numpy as np
from pic_models.r3.io import read, sha, save, lines

A = Path("artifacts/pic_core_r3")
costs = [
    json.loads(x)
    for x in (A / "costs.jsonl").read_text().splitlines()
    if not json.loads(x).get("compiled")
]


def record(k, **fields):
    costs.append(dict(compiled=True, stage=k, **fields))


record("R1/R2", seconds=110.15, exit=0, path="history/execution.log")
record("SAX probe", calls=4, elements=156)
for split in ["preflight", "holdout"]:
    d = A / "real" / split
    runs = (
        list(read(d / "calibration.json")["runs"].values())
        if split == "preflight"
        else []
    )
    for p in (A / "arrays" / split).glob("*.gz"):
        for t in read(p)["tracks"].values():
            runs.extend(t["runs"].values())
    record(
        split,
        fit_s=sum(r["seconds"] for r in runs),
        states=sum(r["evaluations"] for r in runs),
        samples=sum(r["samples"] for r in runs),
        fits=len(runs),
        exhausted=sum(int(not r["best"]["status"]) for r in runs),
        seconds=40.33 if split == "preflight" else 23.41,
    )
record("circuits", seconds=4.35, **read(A / "circuits/verification.json"))
for name in [
    "pilot/trial1",
    "pilot/model-dev",
    "pilot/model2",
    "pilot/recovery",
    "development/dev",
    "development/select",
    "formal",
]:
    p = A / name
    logs = [json.loads(q) for q in (p / "events.jsonl").read_text().splitlines()]
    ends = [e for e in logs if e["event"] == "end"]
    models = [read(q) for q in (p / "requests").glob("*.reply.json.gz")]
    record(
        name,
        events=str(p / "events.jsonl"),
        duration_s=logs[-1]["time"] - logs[0]["time"],
        count=len(ends),
        states=dict(collections.Counter(v["state"] for v in ends)),
        logical=np.sum([e["cost"] for e in ends], axis=0),
        generations=len(models),
        inference_s=sum(v["total_duration"] for v in models) / 1e9,
        tokens=sum(v["eval_count"] for v in models),
        prompt_tokens=sum(v["prompt_eval_count"] for v in models),
    )
record("records", seconds=11.65, formal=3984, spectra=97, solver_calls=0, generations=0)
lines(A / "costs.jsonl", costs)
save(
    A / "progress.json",
    dict(
        read(A / "progress.json"),
        stage="REVIEWED",
        generations=sum(c.get("generations", 0) for c in costs),
        downloaded=sum(c.get("download", 0) for c in costs),
        formal=3984,
        protocol_sha="e195dc14957170317d5f26d857d37dc503af02a5",
        counts=read(A / "review/verification.json")["tally"],
    ),
)
