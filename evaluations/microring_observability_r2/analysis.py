"""Group-level R2 statistics. The independent unit is one paired physical draw."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta

HERE = Path(__file__).parent
RESULTS = HERE / "results"
BOOT = 10000
POWER = ("single", "critical")


def binary(y):
    n = len(y)
    k = int(np.sum(y))
    if n == 0:
        return dict(k=0, n=0, rate=None, ci=None)
    return dict(
        k=k,
        n=n,
        rate=k / n,
        ci=[
            0.0 if not k else float(beta.ppf(0.025, k, n - k + 1)),
            1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)),
        ],
    )


def continuous(values):
    a = np.asarray(values, dtype=float)
    if not len(a):
        return dict(n=0, mean=None, ci=None)
    mean = float(a.mean())
    half = float(1.96 * a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 1 else 0.0
    return dict(n=len(a), mean=mean, ci=[mean - half, mean + half])


def bootstrap(matrix, seed):
    """Common group draws across all strategies in a single family."""
    rng = np.random.default_rng(seed)
    n = len(matrix)
    means = []
    for _ in range(BOOT // 100):
        ix = rng.integers(0, n, (100, n))
        means.append(matrix[ix].mean(axis=1))
    q = np.quantile(np.concatenate(means), [0.025, 0.975, 0.00625, 0.99375], axis=0)
    return [
        dict(delta=float(mu), ci=[float(a), float(b)], adjusted=[float(c), float(d)])
        for mu, (a, b, c, d) in zip(matrix.mean(axis=0), q.T, strict=True)
    ]


def vector(rows, key):
    return np.asarray([float(r[key]) for r in rows])


def upper(k, n):
    return 1.0 if k == n else float(beta.ppf(1 - 0.05 / 4, k + 1, n - k))


def shape_information(vis, singles):
    # Empirical discrete mutual information. Readout = {absent, present, abstain}.
    counts = np.array(
        [
            [sum(v["morph"] == label for v in subset) for label in ("0", "1", "-1")]
            for subset in (vis, singles)
        ]
    )
    p = counts / counts.sum()
    independent = p.sum(1, keepdims=True) * p.sum(0, keepdims=True)
    used = p > 0
    return float(np.sum(p[used] * np.log2(p[used] / independent[used])))


def table(rows):
    vis = [row for row in rows if row["eligible"] == "1"]
    singles = [row for row in rows if row["kind"] in POWER]
    split = [row for row in rows if float(row["span"]) > 0]
    neighbors = [row for row in rows if row["kind"] == "neighbor"]
    v = vector(vis, "visible")
    n = int(rows[0]["budget"])
    result = dict(
        visible=binary(v),
        single_shape=binary(vector(singles, "morph") == 1),
        single_alarm=binary(vector(singles, "alarm") == 1),
        single_specificity=binary(vector(singles, "alarm") == 0),
        split_detection=binary(vector(split, "alarm") == 1),
        detected_if_resolvable=binary(vector(vis, "alarm") == 1),
        detected_if_visible=binary(
            [r["alarm"] == "1" for r in vis if r["visible"] == "1"]
        ),
        other_mode_alarm=binary(vector(neighbors, "alarm") == 1),
        rmse=continuous(vector(rows, "rmse")),
        morphology_unknown=binary(vector(rows, "morph") == -1),
        numerical_failures=binary(vector(rows, "alarm") == -1),
        noiseless=binary(vector(vis, "clean")),
        pre_adc=binary(vector(vis, "unrounded")),
        shape_bits=shape_information(vis, singles),
        shape_bits_per_reading=shape_information(vis, singles) / n,
        hits_per_100_readings=100 * float(v.mean()) / n,
    )
    for key in ("single_alarm", "single_shape"):
        count = result[key]
        count["upper_adjusted"] = upper(count["k"], count["n"])
    if n == 49:
        result.update(
            loo_stability=continuous(vector(rows, "stable_n") / 49),
            loo_any_change=binary(vector(rows, "stable_n") != 49),
            fit_aware_rmse=continuous(vector(rows, "corrected_rmse")),
            fit_aware_alarm=binary(vector(singles, "corrected_alarm") == 1),
            fit_aware_detection=binary(vector(vis, "corrected_alarm") == 1),
            fit_aware_pending=binary(vector(rows, "corrected_alarm") == -1),
            refit_limit=binary([r.get("refit_limit") == "1" for r in rows]),
            rescue_after_restart=binary(
                [
                    r["restart_flip"] == "1"
                    for r in vis
                    if not r.get("primary_gain") or float(r["primary_gain"]) <= 10
                ]
            ),
            confirmed=binary((v == 1) & (vector(vis, "corrected_alarm") == 1)),
            confirmed_false=binary(
                (vector(singles, "morph") == 1)
                & (vector(singles, "corrected_alarm") != 0)
            ),
        )
        count = result["confirmed_false"]
        count["upper_adjusted"] = upper(count["k"], count["n"])
    if rows[0]["method"] == "M6":
        result["replicate_visible"] = binary(vector(vis, "replicate_visible"))
        result["both_visible"] = binary(
            (v == 1) & (vector(vis, "replicate_visible") == 1)
        )
        result["two_scan_agreement"] = binary(
            vector(rows, "replicate_morph") == vector(rows, "morph")
        )
    return result


def direction(rows):
    singles = [r for r in rows if r["kind"] in POWER]
    panels = {}
    for label, subset in (
        ("single", singles),
        ("near_critical", [r for r in singles if r["kind"] == "critical"]),
    ):
        panels[label] = {}
        for channel in ("power", "known", "unknown", "independent", "shared"):

            def field(k):
                return vector(subset, channel + "_" + k)

            cover = field("cover")
            wrong = field("wrong")
            risk = float(wrong.sum() / cover.sum()) if cover.sum() else None
            panels[label][channel] = dict(
                coverage=continuous(cover),
                wrong=continuous(wrong),
                conditional_risk=risk,
                any_wrong_given_covered_group=binary(wrong[cover > 0] > 0),
                unique=int(2 * cover.sum()),
                reversed=int(2 * wrong.sum()),
                twins=2 * len(subset),
                brier=continuous(field("brier")),
                correct=continuous(field("correct")),
            )
    return dict(
        panels=panels,
        maximum_power_difference=float(vector(singles, "swap_error").max()),
        under_count=sum(r["under"] == "1" for r in singles),
        r1_unsupported=binary(vector(singles, "r1_unique")),
        r1_single_alarm=binary(vector(singles, "r1_alarm") == 1),
        r1_split_detection=binary(
            [r["r1_alarm"] == "1" for r in rows if r["eligible"] == "1"]
        ),
        r1_failures=binary(vector(rows, "r1_alarm") == -1),
    )


def paired(arms, tables):
    methods = ["M0", "M1", "M2", "M3", "M4"]
    data = [arms[(m, 49)] for m in methods]
    common = vector(data[0], "eligible") == 1
    matrices = {}
    for key in ("visible", "rmse", "corrected_rmse", "confirmed", "alarm"):
        if key == "confirmed":
            matrix = np.column_stack(
                [
                    (vector(rows, "visible") == 1)
                    & (vector(rows, "corrected_alarm") == 1)
                    for rows in data
                ]
            ).astype(float)
        else:
            matrix = np.column_stack([vector(rows, key) for rows in data])
        if key == "alarm":
            matrix = (matrix == 1).astype(float)
        matrices[key] = matrix[:, 1:] - matrix[:, 0:1]
    comparisons = {m: {} for m in methods[1:]}
    for j, (name, mat) in enumerate(matrices.items()):
        eligible = (
            common
            if name in ("visible", "confirmed", "alarm")
            else np.ones(len(common), dtype=bool)
        )
        for m, stats in zip(
            methods[1:], bootstrap(mat[eligible], 38021 + j), strict=True
        ):
            comparisons[m][name] = stats
    for col, m in enumerate(methods[1:]):
        record = comparisons[m]
        x = matrices["visible"][common, col]
        record["gained"] = int((x == 1).sum())
        record["lost"] = int((x == -1).sum())
        record["n"] = len(x)
        record["passes"] = (
            record["visible"]["adjusted"][0] > 0.05
            and record["rmse"]["adjusted"][1] < 0.005
            and tables[m + "-49"]["single_shape"]["upper_adjusted"] < 0.05
        )
        record["corroborated_exploratory"] = (
            record["confirmed"]["adjusted"][0] > 0.05
            and record["corrected_rmse"]["adjusted"][1] < 0.005
            and tables[m + "-49"]["confirmed_false"]["upper_adjusted"] < 0.05
        )
    return comparisons, matrices


def effects(arms):
    baseline = arms[("M0", 49)]
    eligible = vector(baseline, "eligible") == 1

    def get(m, n, key="visible"):
        return vector(arms[(m, n)], key)[eligible]

    effects = {}
    for m in ("M0", "M1", "M2", "M3", "M4", "M5", "M7"):
        n = 1025 if m == "M7" else 49
        effects[m + "-noise"] = get(m, n, "unrounded") - get(m, n, "clean")
        effects[m + "-adc"] = get(m, n) - get(m, n, "unrounded")
    for n in (25, 49, 97, 193, 385):
        effects[f"uniform_minus_mask-{n}"] = get("M1", n) - get("M5", n)
    for m in ("M1", "M2", "M3", "M4", "M5"):
        for low, high in ((25, 49), (49, 97), (97, 193), (193, 385)):
            effects[f"{m}-{high}_minus_{low}"] = get(m, high) - get(m, low)
    other = {}
    for key, v in effects.items():
        other[key] = dict(
            **continuous(v), gained=int((v > 0).sum()), lost=int((v < 0).sum())
        )
    return other


def analyze(source, out, stage):
    arms = defaultdict(list)
    with gzip.open(source / (stage + ".csv.gz"), "rt") as stream:
        for row in csv.DictReader(stream):
            arms[row["method"], int(row["budget"])].append(
                {k: v for k, v in row.items() if v != ""}
            )
    base = arms["M0", 49]
    ids = [v["group"] for v in base]
    assert len(set(ids)) == len(ids) and len(arms) == 32
    for k, rows in arms.items():
        assert [r["group"] for r in rows] == ids and all(
            int(r["cost"]) == k[1] for r in rows
        )
    for n in (25, 49, 97, 193, 385):
        for k in ("visible", "morph", "rmse", "alarm"):
            assert np.array_equal(vector(arms["M1", n], k), vector(arms["M6", n], k))
    tables = {f"{m}-{n}": table(rows) for (m, n), rows in sorted(arms.items())}
    contrasts, matrices = paired(arms, tables)
    split = [r for r in base if float(r["span"]) > 0]
    flow = Counter(r.get("cause", "visible") for r in split)
    assert flow["visible"] == sum(int(r["visible"]) for r in split)
    decomposition = {
        k: binary([r.get("cause", "visible") == k for r in split])
        for k in (
            "intrinsic",
            "resolution",
            "quantization",
            "noise",
            "mask",
            "sampling",
            "residual",
            "visible",
        )
    }
    decomposition["mask_or_sampling_given_miss"] = binary(
        [r["cause"] in ("sampling", "mask") for r in split if "cause" in r]
    )
    fit_base = vector(base, "alarm")
    fit_full = vector(arms["M7", 1025], "alarm")
    selected = (vector(base, "eligible") == 1) & (fit_base != 1)
    attribution = dict(
        dense_fit_rescues=binary(fit_full[selected] == 1),
        same_49_refit_rescues=binary(vector(base, "corrected_alarm")[selected] == 1),
        registered_but_fit_misses=binary(vector(base, "visible")[selected] == 1),
    )
    strata = {}
    for key in ("resolution", "sigma", "lsb"):
        strata[key] = {}
        for val in np.unique(vector(base, key)):
            ix = (vector(base, key) == val) & (vector(base, "eligible") == 1)
            strata[key][str(val)] = {
                m: binary(vector(arms[m, 49], "visible")[ix])
                for m in ("M0", "M1", "M2", "M3", "M4")
            }
    result = dict(
        groups=len(ids),
        strata=Counter(r["kind"] for r in base),
        arms=tables,
        contrasts=contrasts,
        decomposition=decomposition,
        fit_attribution=attribution,
        direction=direction(base),
        effects=effects(arms),
        instrument_strata=strata,
        r1_cost=sorted(set(int(r["r1_actual_cost"]) for r in base)),
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / (stage + "-summary.json")).write_text(
        json.dumps(result, sort_keys=True, allow_nan=False, indent=2) + "\n"
    )
    with (out / (stage + "-paired.csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "group",
                "kind",
                "eligible",
                "method",
                "delta_visible",
                "delta_rmse",
                "delta_corrected_rmse",
                "delta_confirmed",
                "delta_alarm",
            ]
        )
        for i, r in enumerate(base):
            for j, m in enumerate(("M1", "M2", "M3", "M4")):
                w.writerow(
                    [
                        r["group"],
                        r["kind"],
                        r["eligible"],
                        m,
                        *[a[i, j] for a in matrices.values()],
                    ]
                )
    print(stage, len(ids), dict(flow), {m: v["passes"] for m, v in contrasts.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["development", "sealed", "pilot"])
    p.add_argument("--source", type=Path, default=RESULTS)
    p.add_argument("--out", type=Path, default=RESULTS)
    a = p.parse_args()
    analyze(a.source, a.out, a.stage)
