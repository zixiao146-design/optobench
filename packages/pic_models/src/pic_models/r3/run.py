"""Freeze all identities before a formal read. Do not issue a second formal collection."""

from pathlib import Path
import sys, os, time
from .io import read, save, sha, digest, need, lines
from .protocol import VERSION, LEVELS, SEEDS, SIZE, uid, groups, schedule

SOURCE = [
    "client",
    "engine",
    "solver",
    "protocol",
    "judge",
    "io",
    "model",
    "real",
    "run",
]


def plan(a):
    src = Path(__file__).parent
    cal = a / "real/preflight/calibration.json"
    code = {n: sha(src / (n + ".py")) for n in SOURCE}
    assignment = {s: [g["group"] for g in groups(s)] for s in SIZE}
    allgroups = sum(assignment.values(), [])
    need(len(set(allgroups)) == len(allgroups) == 416, "LEAKAGE")
    return dict(
        code=code,
        protocol=VERSION,
        budget=LEVELS,
        seeds=SEEDS,
        groups=assignment,
        source=sha(cal),
        model=read(cal)["binding"],
        role_file=sha(a / "catalog/roles.json"),
        service=sha(a / "service.json"),
        schedule=digest(list(schedule("formal", 4))),
        calibrated_cards=sha(a / "real/predictions.json"),
        hosted_requests=0,
        model_groups_per_cell=4,
        per_session_cap=2,
        preregister=sha(a / "protocol.md"),
    )


def freeze(a):
    decl = plan(a)
    save(a / "freeze.json", decl, True)
    lines(
        a / "planned.jsonl",
        [dict(r, key=uid(r), state="NOT_RUN") for r in schedule("formal", 4)],
    )
    print("protocol:", digest(decl))


def run(a, split, out, limit=0):
    from .engine import execute

    identity = plan(a)
    if split == "formal":
        need(identity == read(a / "freeze.json"), "FREEZE_CHANGED")
        planned = list(schedule("formal", 4))
        need(
            [
                __import__("json").loads(x)
                for x in (a / "planned.jsonl").read_text().splitlines()
            ]
            == [dict(r, key=uid(r), state="NOT_RUN") for r in planned],
            "DENOMINATOR",
        )
        if limit:
            planned = [
                r
                for r in planned
                if r["index"] == 0 and r["actor"] == "F1" and r["level"] == "main"
            ]
        else:
            need(out.resolve() == (a / "formal").resolve(), "USE_FROZEN_LOCATION")
    else:
        planned = list(schedule(split))
    cal = read(a / "real/preflight/calibration.json")
    rows = execute(out, split, cal, planned, digest(identity))
    if split == "formal" and not limit:
        lines(a / "run_manifest.jsonl", rows)
    return rows
