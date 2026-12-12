"""Paired deletion of the three R1 blocks, then their guards, on each archived measurement."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

import numpy as np

from .realdata import HERE, windows, r1
from .realstats import rows, clustered
from .sampling import select, permitted
from benchmarks.microring_v02.measurements import roles


def observe(win):
    x, p = win["x"], win["p"]
    keep = roles(x, 0)[0]
    guarded = permitted(x)
    grids = {}
    for name, base in (("pool", np.arange(len(x))), ("49", select(x, p, "M1", 49))):
        grids[name + "-full"] = base
        grids[name + "-blocks"] = np.intersect1d(base, keep)
        grids[name + "-guard"] = np.intersect1d(base, guarded)
    grids["M0"] = select(x, p, "M0", 49)
    record = {"id": win["id"], "cohort": win["cohort"]}
    for name, indices in grids.items():
        record[name] = r1.morphology(x[indices], p[indices] / win["scale"])[
            "two_valleys"
        ]
        record[name + "-n"] = len(indices)
    return record


def transitions(scope, inventory):
    bypath = {}
    for name in ("pool", "49"):
        cols = [name + "-full", name + "-blocks", name + "-guard", "M0"]
        eligible = [
            r for r in scope if r["M0-n"] == 49 and all(r[k] is not None for k in cols)
        ]
        result = {}
        for subset in (True, False):
            group = [
                r for r in eligible if inventory[r["id"]]["dense_shape"] == str(subset)
            ]
            if not group:
                continue
            vectors = np.array([[int(r[key]) for key in cols] for r in group])
            differences = np.diff(vectors, axis=1)
            result["dense_yes" if subset else "dense_no"] = dict(
                n=len(group),
                seen=vectors.sum(axis=0).tolist(),
                gained=(differences == 1).sum(axis=0).tolist(),
                lost=(differences == -1).sum(axis=0).tolist(),
                clustered_changes=clustered(
                    [r["id"] for r in group], differences, inventory
                ),
            )
        bypath[name] = dict(
            order=cols, total=len(scope), common=len(eligible), results=result
        )
    return bypath


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE / "results/real")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    inventory = {r["id"]: r for r in rows(args.source / "inventory.csv")}
    paired = {
        ("M1", "49"): "49-full",
        ("pool", "all"): "pool-full",
        ("M5", "all"): "pool-guard",
        ("M0", "49"): "M0",
    }
    baseline = defaultdict(dict)
    for r in rows(args.source / "metrics.csv"):
        key = paired.get((r["method"], r["budget"]))
        if key:
            baseline[r["id"]][key] = r["two_valleys"]
    traces = [observe(win) for win in windows({})]
    if [r["id"] for r in traces] != list(inventory):
        raise ValueError("source order/count changed")
    groups = defaultdict(list)
    for r in traces:
        for k, expected in baseline[r["id"]].items():
            if str(r[k]) != expected:
                raise ValueError(f"frozen decision changed at {r['id']}/{k}")
        groups[r["cohort"]].append(r)
        groups["all"].append(r)
        if inventory[r["id"]]["engineered"] == "True":
            groups["engineering"].append(r)
    summary = {k: transitions(v, inventory) for k, v in groups.items()}
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "real_removal.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=traces[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(traces)
    with (args.out / "real_removal.json").open("x") as stream:
        json.dump(summary, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print("windows", len(traces), "common", summary["all"]["49"]["common"])


if __name__ == "__main__":
    main()
