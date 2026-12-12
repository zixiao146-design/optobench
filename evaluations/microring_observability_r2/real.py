"""R2 retrospective paired diagnostics. No labels or evaluator history are read by selectors."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import tempfile
from time import perf_counter

from .realdata import HERE, windows, v02
from .realfeatures import features, q_diagnostic, sensitivity
from .sampling import select, permitted, BUDGETS
import numpy as np

PROGRAMS = [
    ("M0", 49),
    *((f"M{j}", n) for j in range(1, 6) for n in BUDGETS),
    ("M5", None),
    ("pool", None),
    ("M7", None),
]
TRACE_META = ("id", "source", "chip", "dev", "cohort", "kind", "author", "engineered")
EXTRA = (
    "index",
    "center",
    "half",
    "raw_unit",
    "lab",
    "member",
    "doi",
    "sha256",
    "license",
    "stride",
    "components",
    "laser2_covers",
    "laser3_covers",
    "repeat2_shape",
    "repeat3_shape",
    "direction",
    "source_points",
)


def extract(win, include_all=False):
    meta = {k: win.get(k) for k in TRACE_META}
    x, p, scale = win["x"], win["p"], win["scale"]
    xf, pf = win["full_x"], win["full_p"]
    h = win["half"]
    native = pf / scale
    permitted_r1 = permitted(x)
    monitor = v02.evenly(permitted_r1[np.abs(x[permitted_r1]) >= 0.255], 16)
    idx = select(x, p, "M0", 49)
    if not np.array_equal(x[idx], win["initial"]["x"]) or not np.array_equal(
        p[idx] / scale, win["initial"]["values"]
    ):
        raise ValueError(f"R1 power or coordinate mismatch {win['id']}")
    reference = features(xf, native, h)
    levels, increment, grid = q_diagnostic(pf)
    canonical_step = None if grid is None else grid / scale
    inventory = dict(
        **meta,
        **{k: win.get(k) for k in EXTRA},
        native_points=len(xf),
        eligible_points=len(x),
        permitted_points=len(permitted_r1),
        opening_points=len(idx),
        wing_points=len(monitor),
        opening_with_monitor=len(np.union1d(idx, monitor)),
        span_mhz=(xf[-1] - xf[0]) * h / 0.32,
        min_mhz=xf[0] * h / 0.32,
        max_mhz=xf[-1] * h / 0.32,
        levels=levels,
        min_level_step_raw=increment,
        empirical_step=canonical_step,
        dense_center_offset_mhz=reference["trough_mhz"],
        dense_spacing_mhz=reference["spacing_mhz"],
        dense_wing_sigma=reference["wing_sigma"],
        scale=scale,
        guard=win["guard"],
        dense_shape=reference["two_valleys"],
    )
    view = include_all or win["cohort"] not in ("reserve", "AB-scan")
    packet = None
    if view:
        packet = dict(
            **meta,
            **{k: win.get(k) for k in EXTRA},
            scale=scale,
            guard=win["guard"],
            x=x.tolist(),
            p=p.tolist(),
            full_x=xf.tolist(),
            full_p=pf.tolist(),
            plans=[],
            monitor_indices=monitor.tolist(),
            redistribute=True,
        )
    rows = []
    for method, n in PROGRAMS:
        budget = n or "all"
        row = dict(
            **meta,
            method=method,
            budget=budget,
            scale=scale,
            original=reference["two_valleys"],
        )
        if method == "M7":
            selected = None
            f = reference
            row["n"] = len(xf)
        elif (
            n
            and method != "M0"
            and n > (len(permitted_r1) if method == "M5" else len(x))
        ):
            row.update(
                status="short",
                n=0,
                available=len(permitted_r1) if method == "M5" else len(x),
            )
            rows.append(row)
            continue
        else:
            selected = (
                np.arange(len(x)) if method == "pool" else select(x, p, method, n)
            )
            if n and method != "M0" and len(np.unique(selected)) != n:
                raise ValueError("readout budget changed")
            f = features(x[selected], p[selected] / scale, h)
            row["n"] = len(selected)
        a, b = reference["two_valleys"], f["two_valleys"]
        valid = a is not None and b is not None
        row.update(
            **f,
            status="ok" if valid else "insufficient_wings",
            retained=int(b) if valid and a else None,
            lost=int(not b) if valid and a else None,
            added=int(b) if valid and not a else None,
        )
        for key in ("trough_mhz", "power_min", "width_mhz", "separation_mhz"):
            row[key + "_error"] = (
                abs(f[key] - reference[key])
                if f[key] is not None and reference[key] is not None
                else None
            )
        if valid and a and b:
            endpoint_error = max(
                abs(f[k] - reference[k]) for k in ("left_mhz", "right_mhz")
            )
            row["pair_endpoint_max_error_mhz"] = endpoint_error
            row["pair_same_neighborhood"] = int(
                endpoint_error < reference["separation_mhz"] / 2
            )
        row["spacing_dense_width_ratio"] = (
            f["spacing_mhz"] / reference["width_mhz"]
            if reference["width_mhz"]
            else None
        )
        rows.append(row)
        if view and method != "pool":
            packet["plans"].append(
                dict(
                    method=method,
                    budget=budget,
                    n=row["n"],
                    status=row["status"],
                    indices=None if selected is None else selected.tolist(),
                    scale=scale,
                    **f,
                )
            )
    first = rows[0]
    inventory.update(
        m0_shape=first["two_valleys"],
        m0_trough_mhz=first["trough_mhz"],
        m0_wing_sigma=first["wing_sigma"],
    )
    stats, points = sensitivity(win, idx, first, canonical_step)
    tests = [
        dict(
            **meta,
            baseline=first["two_valleys"],
            test=name,
            flips=values[0],
            valid=values[1],
            n=values[2],
        )
        for name, values in stats.items()
    ]
    if packet:
        packet["sensitivity"] = stats
        packet["flip_indices"] = [r["index"] for r in points if r["flip"] == 1]
    return inventory, rows, tests, points, packet


def write_rows(path, rows):
    if not rows:
        raise ValueError(path)
    cols = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize(rows):
    indexed = defaultdict(list)
    for row in rows:
        for scope in (
            row["cohort"] + "/all",
            row["cohort"] + "/" + row["source"],
            "chip/" + row["cohort"] + "/" + row["chip"],
            "device/" + row["cohort"] + "/" + row["chip"] + "/" + row["dev"],
        ):
            indexed[scope, row["method"], row["budget"]].append(row)
        if row["engineered"]:
            indexed["engineered", row["method"], row["budget"]].append(row)
    summaries = []
    for (scope, method, budget), group in indexed.items():
        nums = [r for r in group if r["status"] == "ok"]
        count = Counter(r["status"] for r in group)
        yes = sum(r["original"] for r in nums)
        unchanged = sum(r["retained"] or 0 for r in nums)
        added = sum(r["added"] or 0 for r in nums)
        summary = dict(
            scope=scope,
            method=method,
            budget=budget,
            total=len(group),
            n=len(nums),
            short=count["short"],
            unknown=count["insufficient_wings"],
            dense_positive=yes,
            sampled_positive=unchanged + added,
            retained=unchanged,
            lost=yes - unchanged,
            added=added,
            retained_fraction=unchanged / yes if yes else None,
            lost_fraction=(yes - unchanged) / yes if yes else None,
            added_fraction=added / (len(nums) - yes) if len(nums) > yes else None,
        )
        for field in (
            "trough_mhz_error",
            "power_min_error",
            "width_mhz_error",
            "separation_mhz_error",
            "spacing_dense_width_ratio",
            "wing_sigma",
            "rise_sigma",
            "peak_gap_fraction",
        ):
            values = [r[field] for r in nums if r[field] is not None]
            summary[field + "_median"] = float(np.median(values)) if values else None
            summary[field + "_n"] = len(values)
        summaries.append(summary)
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--out", type=Path, default=HERE / "results/real")
    parser.add_argument(
        "--view", type=Path, default=Path(".optobench-real-chips/r2/real-view.json.gz")
    )
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    start = perf_counter()
    out = args.out
    if out.exists() or args.view.exists():
        raise FileExistsError("Select a fresh --out and --view")
    out.parent.mkdir(exist_ok=True, parents=True)
    args.view.parent.mkdir(exist_ok=True, parents=True)
    audit = {}
    inventories = []
    metrics = []
    tests = []
    points = []
    viewer_count = 0
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        stage = Path(folder) / "real"
        stage.mkdir()
        with (
            ProcessPoolExecutor(max_workers=args.workers) as workers,
            gzip.open(args.view.with_suffix(".part"), "wt", compresslevel=2) as viewer,
        ):
            from itertools import islice

            stream = iter(windows(audit, args.pilot))
            while group := list(islice(stream, 60)):
                for inventory, rows, stress, loo, packet in workers.map(
                    extract, group, chunksize=2
                ):
                    inventories.append(inventory)
                    metrics.extend(rows)
                    tests.extend(stress)
                    points.extend(loo)
                    if packet:
                        viewer.write(
                            json.dumps(
                                packet,
                                ensure_ascii=False,
                                allow_nan=False,
                                separators=(",", ":"),
                            )
                            + "\n"
                        )
                        viewer_count += 1
                print(
                    len(inventories),
                    group[-1]["source"],
                    "elapsed",
                    round(perf_counter() - start, 1),
                    flush=True,
                )
        if len({r["id"] for r in inventories}) != len(inventories):
            raise ValueError("duplicated window id")
        audit.update(
            cohorts=dict(Counter(r["cohort"] for r in inventories)),
            viewer_windows=viewer_count,
            processed=len(inventories),
            plans=len(metrics),
            loo=len(points),
            tests=len(tests),
        )
        for name, rows in (
            ("inventory", inventories),
            ("metrics", metrics),
            ("sensitivity", tests),
            ("loocv", points),
            ("summary", summarize(metrics)),
        ):
            write_rows(stage / (name + ".csv"), rows)
        (stage / "audit.json").write_text(
            json.dumps(audit, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
        stage.rename(out)
        args.view.with_suffix(".part").rename(args.view)
    print(
        f"complete {len(inventories)} real windows / {viewer_count} interactive; {perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    main()
