"""Descriptive cross-tabs of existing sealed outcomes. No re-fitting or new criteria."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from itertools import islice
import json
from pathlib import Path

from .analysis import RESULTS, binary, continuous


def run(source, out):
    rows = []
    methods = ("M0", "M1", "M2", "M3", "M4", "M7")
    bins = defaultdict(list)
    with gzip.open(source / "sealed.csv.gz", "rt") as stream:
        records = csv.DictReader(stream)
        while chunk := list(islice(records, 32)):
            selected = {
                r["method"]: r
                for r in chunk
                if r["budget"] == "49" or r["method"] == "M7"
            }
            base = selected["M0"]
            full = selected["M7"]
            eligible = base["eligible"] == "1"
            split = float(base["span"]) > 0
            symmetry = base["kind"] in ("single", "critical")
            if symmetry:
                status = "exchange_symmetric_power"
            elif not split:
                status = "neighbor_interference"
            elif not int(base["intrinsic"]):
                status = "no_ideal_target"
            elif not eligible:
                status = "blurred_or_unresolved"
            elif not int(full["visible"]):
                status = "missed_on_measured_grid"
            else:
                status = "registered"
            record = dict(
                group=base["group"],
                kind=base["kind"],
                full_status=status,
                eligible=int(eligible),
                m0_first_recovery=base["cause"],
                r1_alarm=base["r1_alarm"],
            )
            for m in methods:
                r = selected[m]
                for field in (
                    "morph",
                    "visible",
                    "alarm",
                    "corrected_alarm",
                    "stable_n",
                    "refit_limit",
                ):
                    record[m + "_" + field] = r[field]
                for name, include in (
                    ("resolvable", eligible),
                    ("backscatter", split),
                    ("single", symmetry),
                    ("neighbor", not symmetry and not split),
                ):
                    if include:
                        bins[m, name].append(r)
            rows.append(record)
    assert len(rows) == 5000
    out.mkdir(parents=True, exist_ok=True)
    with (out / "full-status.csv").open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    summary = {"full": Counter(r["full_status"] for r in rows), "arms": {}}
    for (m, name), part in sorted(bins.items()):
        stats = {}
        for k in ("morph", "visible", "alarm", "corrected_alarm"):
            if part[0][k] != "":
                stats[k] = binary([r[k] == "1" for r in part])
        stats["shape_without_registered_pair"] = binary(
            [r["morph"] == "1" and r["visible"] != "1" for r in part]
        )
        if m != "M7":
            stats["stability_when_called"] = continuous(
                [int(r["stable_n"]) / 49 for r in part if r["morph"] == "1"]
            )
        summary["arms"][m + "-" + name] = stats
    for m in methods[:-1]:
        eligible = [r for r in rows if r["eligible"]]
        summary[m + "-overlap"] = dict(
            retained=binary(
                [r[m + "_visible"] == "1" for r in eligible if r["M7_visible"] == "1"]
            ),
            added=binary(
                [r[m + "_visible"] == "1" for r in eligible if r["M7_visible"] == "0"]
            ),
            change_vs_uniform=continuous(
                [int(r[m + "_visible"]) - int(r["M1_visible"]) for r in eligible]
            ),
        )
    with (out / "cross-tabs.json").open("x") as f:
        json.dump(summary, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
    print(summary["full"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=RESULTS)
    p.add_argument("--out", type=Path, default=RESULTS)
    a = p.parse_args()
    run(a.source, a.out)
