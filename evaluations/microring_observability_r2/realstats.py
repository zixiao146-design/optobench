"""Public-table pairing and independent check of Wang locator 49 against its pre-R2 opening."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks
from evaluations.microring_real_chips.observations import morphology

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / "results/real"
SCHEMES = ("M0", "M1", "M2", "M3", "M4", "M5", "pool", "M7")
EXPLORATORY_SEED = 64312


def rows(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def wang49(source, record):
    legacy = HERE.parent / "real_chip_feasibility/results/example-opening.csv"
    x, p = np.array(
        [[float(r["offset_mhz"]), float(r["normalized_power"])] for r in rows(legacy)]
    ).T
    r2 = [r for r in rows(source / "loocv.csv") if r["id"] == "Wang-049"]
    np.testing.assert_allclose(
        x, [float(r["offset_mhz"]) for r in r2], atol=1e-11, rtol=0
    )
    np.testing.assert_array_equal(p, [float(r["power"]) for r in r2])
    z = x * 0.32 / 400
    baseline = morphology(z, p)
    s = baseline["wing_mad_sigma"]
    minima = find_peaks(-p, distance=3, prominence=5 * s)[0]
    left, right = next(
        (a, b)
        for a, b in zip(minima, minima[1:])
        if np.isclose(z[b] - z[a], baseline["separation_x"], rtol=0, atol=1e-14)
    )
    segment = slice(left, right + 1)
    values = {
        "left_mhz": x[left],
        "right_mhz": x[right],
        "separation_mhz": x[right] - x[left],
        "max_gap_mhz": max(np.diff(x[segment])),
        "rise_sigma": (max(p[segment]) - max(p[left], p[right])) / s,
    }
    for field, value in values.items():
        np.testing.assert_allclose(float(record[field]), value, rtol=0, atol=1e-11)
    np.testing.assert_allclose(
        list(values.values()),
        [-278.586, -3.927, 274.659, 145.350, 5.261],
        rtol=0,
        atol=0.0005,
    )
    removed = [
        i
        for i in range(len(z))
        if not morphology(np.delete(z, i), np.delete(p, i))["two_valleys"]
    ]
    original = [int(r["index"]) for r in r2 if r["flip"] == "1"]
    if (len(z), len(removed), removed) != (49, 8, original):
        raise ValueError("Wang point deletion mismatch")
    return dict(**values, n=len(z), removed_indices=removed)


def grouping(entry):
    team = {
        "EPFL et al.": "EPFL",
        "IQA/USTC et al.": "USTC",
        "USTC et al.": "USTC",
    }.get(entry["lab"], entry["lab"])
    # The B wide scans provide two acquisitions with some repeated nominal resonances.
    resonance = entry["center"] if entry["source"] == "Shi" else entry["id"]
    return team, entry["chip"], entry["dev"], resonance


def clustered(ids, values, inventory):
    if not ids:
        return None
    clusters = defaultdict(list)
    for i, v in zip(ids, values, strict=True):
        clusters[grouping(inventory[i])].append(v)
    counts = []
    for _ in range(4):
        counts.append(len(clusters))
        temp = defaultdict(list)
        for key, collection in sorted(clusters.items()):
            temp[key[:-1]].append(np.mean(collection, axis=0))
        clusters = temp
    ordered = np.array(clusters[()])
    low = high = None
    if len(ordered) > 1:
        rng = np.random.default_rng(EXPLORATORY_SEED)
        resamples = rng.integers(len(ordered), size=(10000, len(ordered)))
        low, high = np.percentile(
            np.mean(ordered[resamples], axis=1), [2.5, 97.5], axis=0
        )
    return {
        "by_cluster": dict(
            zip(
                ("teams", "chip_groups", "devices", "centers"),
                counts[::-1],
                strict=True,
            )
        ),
        "mean": np.mean(ordered, axis=0).tolist(),
        "lower": None if low is None else low.tolist(),
        "upper": None if high is None else high.tolist(),
    }


def contrast(ids, inventory, selected, positive):
    chosen = [
        i for i in ids if (selected[i]["M7"]["two_valleys"] == "True") == positive
    ]
    m = [
        [int(selected[i][k]["two_valleys"] == "True") for k in SCHEMES] for i in chosen
    ]
    if not chosen:
        return {"n": 0}
    mat = np.array(m)
    effect = np.c_[mat, mat[:, 1:5] - mat[:, [0]]]
    return dict(
        n=len(chosen),
        counts=mat.sum(axis=0).tolist(),
        same_pair_neighborhood=[
            sum(selected[i][k]["pair_same_neighborhood"] == "1" for i in chosen)
            for k in SCHEMES
        ]
        if positive
        else None,
        paired_vs_m0={
            k: [
                int(np.sum((mat[:, col] == a) & (mat[:, 0] == b)))
                for a, b in ((1, 1), (1, 0), (0, 1), (0, 0))
            ]
            for col, k in enumerate(SCHEMES)
        },
        clustered=clustered(chosen, effect, inventory),
    )


def analyze(scope, inventory, selected, tests):
    subset = [
        i
        for i in scope
        if all(
            selected[i][k]["status"] == "ok"
            and (k in ("M5", "pool", "M7") or selected[i][k]["n"] == "49")
            for k in SCHEMES
        )
    ]
    account = Counter(
        "".join(
            str(int(selected[i][k]["two_valleys"] == "True"))
            for k in ("M7", "pool", "M5", "M0")
        )
        for i in subset
    )
    errors = {}
    for k in SCHEMES:
        errors[k] = {}
        for field in (
            "trough_mhz_error",
            "power_min_error",
            "width_mhz_error",
            "separation_mhz_error",
            "spacing_dense_width_ratio",
        ):
            v = [float(selected[i][k][field]) for i in subset if selected[i][k][field]]
            errors[k][field] = [len(v), float(np.median(v)) if v else None]
    stress = {}
    for kind in next(iter(tests.values())):
        exposure = [tests[i][kind] for i in scope]
        n = sum(row[1] > 0 for row in exposure)
        stress[kind] = dict(
            windows_with_any_flip=sum(row[0] > 0 for row in exposure),
            windows_tested=n,
            windows_not_tested=len(scope) - n,
            flipped=sum(row[0] for row in exposure),
            valid=sum(row[1] for row in exposure),
            attempts=sum(row[2] for row in exposure),
        )
    return dict(
        total=len(scope),
        common_49=len(subset),
        patterns=dict(sorted(account.items())),
        dense_yes=contrast(subset, inventory, selected, True),
        dense_no=contrast(subset, inventory, selected, False),
        errors=errors,
        sensitivity_all_openings=stress,
    )


def summarize(source):
    audit = json.loads((source / "audit.json").read_text())
    inventory = {r["id"]: r for r in rows(source / "inventory.csv")}
    selected = defaultdict(dict)
    statuses = Counter()
    for r in rows(source / "metrics.csv"):
        name = r["method"]
        statuses[r["status"]] += 1
        if r["budget"] == ("all" if name in ("M5", "pool", "M7") else "49"):
            if name in selected[r["id"]]:
                raise ValueError("Duplicate measured pairing key")
            selected[r["id"]][name] = r
    tests = defaultdict(dict)
    for r in rows(source / "sensitivity.csv"):
        tests[r["id"]][r["test"]] = tuple(int(r[k]) for k in ("flips", "valid", "n"))
    if (len(inventory), sum(statuses.values()), sum(map(len, tests.values()))) != (
        audit["processed"],
        audit["plans"],
        audit["tests"],
    ):
        raise ValueError("Audit counts disagree")
    if not all(len(plans) == len(SCHEMES) for plans in selected.values()) or set(
        inventory
    ) != set(selected):
        raise ValueError("Incomplete measured pairing")
    scopes = defaultdict(list)
    for i, r in inventory.items():
        scopes[r["cohort"]].append(i)
        scopes["all"].append(i)
        if r["cohort"] not in ("reserve", "AB-scan"):
            scopes["viewer"].append(i)
        if r["engineered"] == "True":
            scopes["engineering"].append(i)
    return dict(
        schemes=list(SCHEMES),
        clustered_column_order=[*SCHEMES, "M1-M0", "M2-M0", "M3-M0", "M4-M0"],
        paired_cells="both, method only, M0 only, neither",
        test="retrospective paired team bootstrap, 10000 draws",
        seed=EXPLORATORY_SEED,
        pattern="M7,pool,M5-all,M0",
        statuses=dict(statuses),
        exclusions=dict(Counter(r[-1] for r in audit["exclusions"])),
        wang49=wang49(source, selected["Wang-049"]["M0"]),
        cohorts={k: analyze(v, inventory, selected, tests) for k, v in scopes.items()},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT)
    parser.add_argument(
        "--out", type=Path, default=HERE / "results/real_statistics.json"
    )
    args = parser.parse_args()
    result = summarize(args.source)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    with args.out.open("x") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["statuses"], result["wang49"])


if __name__ == "__main__":
    main()
