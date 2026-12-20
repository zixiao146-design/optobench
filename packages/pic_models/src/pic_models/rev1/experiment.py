"""Versioned matrix, frozen before any formal acquisition. IDs include the split."""

import sys, time, platform, json, os
from pathlib import Path
import numpy as np
from . import A, OLD, VERSION
from ..r3.protocol import FAMILIES, DOMAINS, LEVELS, IQ, POWER, GRID, TASKS, METHODS
from ..r3.io import digest, save, sha, read, need, lines, encode
from ..r3.judge import synth
from .certificate import CAP
from .public import threshold

SEEDS = {
    "dev": "development-r31-ff191",
    "formal": "official-r31-b844",
    "recovery": "interruption-r31-b032",
}


def uid(row):
    return digest([VERSION, row])[:24]


def groups(split):
    for k in FAMILIES:
        for d in DOMAINS:
            for i in range(dict(dev=3, formal=32, recovery=1)[split]):
                yield dict(
                    kind=k,
                    domain=d,
                    index=i,
                    group=digest([SEEDS[split], k, d, i])[:20],
                    split=split,
                )


def agenda(split, model=True):
    jobs = []
    for g in groups(split):
        for task in TASKS:
            levels = (
                ["main", "low", "high"]
                if g["index"] < (4 if split == "formal" else 1)
                else ["main"]
            )
            for level in levels:
                for actor in METHODS:
                    jobs.append(
                        dict(**g, task=task, level=level, actor=actor, repeat=0)
                    )
            if model and (
                (split == "formal" and g["index"] < 4)
                or (split == "dev" and g["index"] == 1)
            ):
                for j in range(3 if split == "formal" and g["index"] == 0 else 1):
                    jobs.append(
                        dict(**g, task=task, level="main", actor="local", repeat=j)
                    )
    return sorted(jobs, key=lambda x: x["actor"] == "local")


def sample():
    return [
        r
        for r in agenda("formal", False)
        if r["index"] == 0 and r["level"] == "main" and r["actor"] == "F1"
    ]


def cal():
    return read(OLD / "real/preflight/calibration.json")


def bank(split):
    cards = cal()
    groups_data = {}
    for g in groups(split):
        p, h = synth(g, cards)
        groups_data[g["group"]] = dict(public=p, latent=h, hidden_hash=digest(h))
    return dict(
        groups=groups_data, axis=dict(power=POWER, iq=IQ, grid=GRID), protocol=VERSION
    )


def source():
    root = Path(__file__).resolve().parents[1]
    modules = [
        "rev1/" + n
        for n in (
            "__init__",
            "public",
            "certificate",
            "client",
            "grade",
            "experiment",
            "engine",
            "verify",
            "tables",
            "retrospective",
            "cascade",
        )
    ] + [
        "r3/" + n
        for n in (
            "protocol",
            "run",
            "solver",
            "judge",
            "records",
            "io",
            "network",
            "model",
            "check_circuit",
            "real",
            "engine",
        )
    ]
    return {
        n: sha(root / (n + ".py")) for n in modules if (root / (n + ".py")).exists()
    }


def protocol():
    return dict(
        protocol=VERSION,
        code=source(),
        seed=SEEDS,
        cap=CAP,
        threshold=[threshold(i) for i in range(65)],
        levels=LEVELS,
        service=sha(A / "service.json"),
        calibration=sha(OLD / "real/preflight/calibration.json"),
        schedule=digest(agenda("formal")),
        subset={
            str(24 * n): [g["group"] for g in groups("formal") if g["index"] < n]
            for n in (4, 2, 1)
        },
        text=sha(A / "protocol.md"),
        inputs=sha(A / "inputs.json"),
        states=sha(A / "states.gz"),
        max_requests=576,
    )


def freeze():
    states = bank("formal")
    previous = set(sum(read(OLD / "freeze.json")["groups"].values(), []))
    ids = [g["group"] for s in SEEDS for g in groups(s)] + list(
        read(A / "controls/controls.gz")
    )
    need(not (set(ids) & previous) and len(set(ids)) == len(ids), "GROUP_LEAK")
    rows = agenda("formal")
    need(len(set(uid(r) for r in rows)) == len(rows) == 3984, "COUNT")
    save(A / "states.gz", states, True)
    lines(A / "planned.jsonl", [dict(**r, key=uid(r), state="NOT_RUN") for r in rows])
    save(A / "freeze.json", protocol(), True)
    print("OB-PIC-3.1", sha(A / "freeze.json"), len(rows))


def check():
    need(digest(protocol()) == digest(read(A / "freeze.json")), "FREEZE")
    need(
        [json.loads(q) for q in (A / "planned.jsonl").read_text().splitlines()]
        == [dict(**r, key=uid(r), state="NOT_RUN") for r in agenda("formal")],
        "PLANNED",
    )
    return read(A / "states.gz")
