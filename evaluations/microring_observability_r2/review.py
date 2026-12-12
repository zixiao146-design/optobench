"""Independent standard-library recount of released R2 tables. No private seed needed."""

import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
from itertools import islice
import json
from math import comb, fsum, isclose
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "results"
BASE = "b89be2a6a7e214a2a688879aea641c7c8227e65e"
FREEZE = "c55d63b1889a018d5a541e5aa0c5e2a0fbcb793b"
HISTORIC = (
    "benchmarks/microring",
    "benchmarks/microring_v02",
    "benchmarks/microring_v03",
    "evaluations/microring_real_chips",
    "evaluations/real_chip_feasibility",
    "evaluations/microring_evidence_controls",
    "evaluations/microring_qwen",
    "docs/microring-exam",
)
ARMS = {
    (m, n) for m in ("M1", "M2", "M3", "M4", "M5", "M6") for n in (25, 49, 97, 193, 385)
} | {("M0", 49), ("M7", 1025)}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def check_design():
    hist = {name: git("rev-parse", BASE + ":" + name) for name in HISTORIC}
    for name, value in hist.items():
        check(git("rev-parse", "HEAD:" + name) == value, name)
    subprocess.run(
        ["git", "diff", "--exit-code", BASE, "--", *HISTORIC], cwd=ROOT, check=True
    )
    paths = [HERE / "freeze.json", HERE / "mask.py"]
    lock = json.loads(paths[0].read_text())
    for name, expected in lock["frozen"].items():
        p = HERE / name
        check(file_hash(p) == expected, name)
        paths.append(p)
    check(
        file_hash(HERE / "mask.py") in (HERE / "preregistration.md").read_text(),
        "mask commitment",
    )
    for p in paths:
        check(
            git("hash-object", str(p))
            == git("rev-parse", FREEZE + ":" + str(p.relative_to(ROOT))),
            str(p),
        )
    return hist


def scan(path, stage, expected):
    data = json.loads((path / (stage + "-summary.json")).read_text())
    paired = rows(path / (stage + "-paired.csv"))
    removed = rows(path / (stage + "-removal.csv"))
    ids = set()
    counts = Counter()
    errors = {a: [] for a in ARMS}
    causes = Counter()
    detail = Counter()
    with gzip.open(path / (stage + ".csv.gz"), "rt", newline="") as f:
        src = csv.DictReader(f)
        while bunch := list(islice(src, 32)):
            arm = {(r["method"], int(r["budget"])): r for r in bunch}
            check(set(arm) == ARMS, "missing arm")
            base = arm["M0", 49]
            gid = base["group"]
            check(gid not in ids, "duplicate group")
            ids.add(gid)
            single = base["kind"] in ("single", "critical")
            eligible = base["eligible"] == "1"
            check(not (single and eligible), "invalid truth")
            counts["single"] += single
            counts["eligible"] += eligible
            if single:
                check(float(base["swap_error"]) < 1e-12, "power identity")
                for channel in ("power", "unknown", "independent"):
                    check(
                        float(base[channel + "_cover"]) == 0
                        and float(base[channel + "_brier"]) == 0.25,
                        "symmetry",
                    )
            if float(base["span"]) > 0:
                causes[base["cause"] or "visible"] += 1
            for a, r in arm.items():
                m, n = a
                check(
                    all(
                        r[k] == base[k]
                        for k in ("group", "kind", "span", "eligible", "resolution")
                    )
                    and int(r["cost"]) == n,
                    gid,
                )
                if m == "M6" or a == ("M5", 49):
                    equal = arm["M1", n] if m == "M6" else base
                    check(
                        all(
                            r[k] == equal[k]
                            for k in ("rmse", "visible", "morph", "alarm")
                        ),
                        gid,
                    )
                check(
                    r["visible"] == "0" or (eligible and r["morph"] == "1"),
                    "unregistered pair",
                )
                counts[a, "vis"] += int(r["visible"])
                counts[a, "false"] += single and r["morph"] == "1"
                counts[a, "alarm"] += eligible and r["alarm"] == "1"
                errors[a].append(float(r["rmse"]))
            if eligible:
                drop = next(removed)
                check(
                    drop["group"] == gid
                    and drop["49-full"] == arm["M1", 49]["visible"]
                    and drop["1025-full"] == arm["M7", 1025]["visible"]
                    and drop["M0"] == base["visible"],
                    gid,
                )
                if base["visible"] == "0":
                    detail["eligible_miss"] += 1
                    detail["gained_noisy_full"] += int(drop["1025-full"])
                if base["alarm"] != "1":
                    flag = (
                        arm["M7", 1025]["alarm"] == "1",
                        base["corrected_alarm"] == "1",
                    )
                    detail[
                        "both"
                        if all(flag)
                        else "dense_only"
                        if flag[0]
                        else "refit_only"
                        if flag[1]
                        else "neither"
                    ] += 1
            for m in ("M1", "M2", "M3", "M4"):
                p = next(paired)
                r = arm[m, 49]
                check(
                    p["group"] == gid
                    and p["method"] == m
                    and p["eligible"] == base["eligible"],
                    "pairing",
                )
                for k in ("visible", "rmse", "corrected_rmse", "alarm", "confirmed"):

                    def val(item):
                        if k == "confirmed":
                            return int(
                                item["visible"] == "1"
                                and item["corrected_alarm"] == "1"
                            )
                        if k == "alarm":
                            return int(item[k] == "1")
                        return float(item[k])

                    check(float(p["delta_" + k]) == val(r) - val(base), gid + " " + k)
    check(next(removed, None) is None and next(paired, None) is None, "unpaired tail")
    check(len(ids) == expected == data["groups"], stage)
    gates = {}
    for a in sorted(ARMS):
        label = f"{a[0]}-{a[1]}"
        s = data["arms"][label]
        check(
            isclose(fsum(errors[a]) / expected, s["rmse"]["mean"], abs_tol=1e-14), label
        )
        for k, fld, den in (
            ("vis", "visible", "eligible"),
            ("false", "single_shape", "single"),
            ("alarm", "detected_if_resolvable", "eligible"),
        ):
            check(
                (counts[a, k], counts[den]) == (s[fld]["k"], s[fld]["n"]),
                label + " " + k,
            )
        if a[1] == 49 and a[0] in data["contrasts"]:
            c = data["contrasts"][a[0]]
            delta = (counts[a, "vis"] - counts[("M0", 49), "vis"]) / counts["eligible"]
            check(isclose(delta, c["visible"]["delta"]), "gain")
            # Invert the exact binomial bound by evaluating the CDF at the 5% limit.
            n = counts["single"]
            p = fsum(
                comb(n, j) * 0.05**j * 0.95 ** (n - j)
                for j in range(counts[a, "false"] + 1)
            )
            passes = (
                c["visible"]["adjusted"][0] > 0.05
                and c["rmse"]["adjusted"][1] < 0.005
                and p < 0.0125
            )
            check(passes == c["passes"], "gate " + label)
            gates[label] = passes
    for k, v in causes.items():
        check(data["decomposition"][k]["k"] == v, k)
    return ids, dict(
        groups=len(ids),
        arms=len(ARMS),
        paired_rows=4 * len(ids),
        eligible=counts["eligible"],
        single=counts["single"],
        gates=gates,
        miss_detail=detail,
        backscatter=causes,
    )


def measured(path):
    inputs = {r["id"]: r for r in rows(path / "real/inventory.csv")}
    check(len(inputs) == 3598, "measured windows")
    scheme = Counter()
    r1 = Counter()
    for row in rows(path / "real/metrics.csv"):
        uid = row["id"]
        meta = inputs[uid]
        check(uid in inputs and row["cohort"] == meta["cohort"], uid)
        scheme[uid] += 1
        if row["method"] == "M0":
            check(row["two_valleys"] == meta["m0_shape"], uid)
        if row["method"] == "M7":
            check(row["two_valleys"] == meta["dense_shape"], uid)
        if (
            meta["cohort"] == "R1"
            and row["budget"] == "49"
            and meta["dense_shape"] == "True"
        ):
            r1[row["method"]] += int(row["two_valleys"] == "True")
    check(len(scheme) == 3598 and set(scheme.values()) == {29}, "measured matrix")
    check([r1["M" + str(i)] for i in range(5)] == [32, 67, 64, 65, 67], "R1")
    removal = [
        r
        for r in rows(path / "real_removal.csv")
        if r["cohort"] == "R1" and inputs[r["id"]]["dense_shape"] == "True"
    ]
    stages = ["pool-full", "pool-blocks", "pool-guard", "M0"]
    check(len(removal) == 88, "dense-positive R1")
    loss = Counter(
        next(k for k in stages if row[k] == "False")
        for row in removal
        if row["M0"] == "False"
    )
    check([loss[k] for k in stages] == [1, 16, 26, 13], "R1 loss")
    drops = []
    flips = Counter()
    total = 0
    for row in rows(path / "real/loocv.csv"):
        total += 1
        if row["flip"] == "1":
            flips[row["id"]] += 1
            if row["id"] == "Wang-049":
                drops.append(int(row["index"]))
    check(drops == [4, 6, 7, 14, 15, 41, 42, 44], "Wang-049")
    check(
        total == sum(int(r["opening_points"]) for r in inputs.values()), "leave-one-out"
    )
    return dict(
        windows=len(inputs),
        plans=sum(scheme.values()),
        point_deletions=total,
        flipped=sum(flips.values()),
        affected=len(flips),
        wang49=drops,
        r1_kept=r1,
        r1_lost=loss,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DATA)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    report = dict(history=check_design(), real=measured(a.source))
    dev, report["development"] = scan(a.source, "development", 2000)
    sealed, report["sealed"] = scan(a.source, "sealed", 5000)
    check(dev.isdisjoint(sealed), "overlap")
    verified = DATA / "verification.json"
    if verified.exists():
        reference = json.loads(verified.read_text())
        check(reference["recount"] == report, "recount changed")
        for name, digest in reference["artifacts"].items():
            check(file_hash(HERE / name) == digest, name)
    if a.out:
        with a.out.open("x") as f:
            json.dump(report, f, sort_keys=True, indent=2)
    print(
        json.dumps({k: v for k, v in report.items() if k != "history"}, sort_keys=True)
    )


if __name__ == "__main__":
    main()
