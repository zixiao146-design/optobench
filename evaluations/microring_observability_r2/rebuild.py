"""Rebuild every R2 scientific table in a fresh directory and compare bytes."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLISHED = HERE / "results"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def run(out, seed, workers):
    if git("status", "--porcelain"):
        raise ValueError("use a clean checkout")
    out.mkdir(parents=True, exist_ok=False)
    report = dict(
        checkout=git("rev-parse", "HEAD"), seed_sha256=digest(seed), runs=[], matched={}
    )
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        PYTHONPATH=str(ROOT / "src"),
        PYTHONNOUSERSITE="1",
    )

    def execute(name, *args):
        module = "evaluations.microring_observability_r2." + name
        start = monotonic()
        print(name, args[0], flush=True)
        proc = subprocess.run(
            [sys.executable, "-m", module, *map(str, args)],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        (out / f"{len(report['runs']):02}-{name}.log").write_text(proc.stdout)
        if proc.returncode:
            raise RuntimeError(proc.stdout[-3000:])
        record = dict(
            module=name, exit=proc.returncode, seconds=round(monotonic() - start, 3)
        )
        if name == "matrix":
            info = json.loads(proc.stdout.splitlines()[-1])
            if info["reused_shards"]:
                raise ValueError("old shards")
            record.update(info)
        report["runs"].append(record)

    def compare(items):
        for rel in items:
            actual = digest(out / rel)
            if digest(PUBLISHED / rel) != actual:
                raise ValueError(f"different result: {rel}")
            report["matched"][str(rel)] = actual

    for stage in ("sealed", "development"):
        execute(
            "matrix",
            stage,
            "--out",
            out,
            "--state",
            out / "shards",
            "--seedfile",
            seed,
            "--workers",
            workers,
        )
        execute("analysis", stage, "--source", out, "--out", out)
        execute("mask", stage, "--source", out, "--out", out, "--seedfile", seed)
        compare(
            [
                stage + suffix
                for suffix in (
                    ".csv.gz",
                    "-summary.json",
                    "-paired.csv",
                    "-removal.json",
                    "-removal.csv",
                )
            ]
        )
    execute("real", "--workers", 5, "--out", out / "real", "--view", out / "view.gz")
    execute(
        "realstats", "--source", out / "real", "--out", out / "real_statistics.json"
    )
    execute("realmask", "--source", out / "real", "--out", out)
    execute("viewer", "--archive", out / "view.gz", "--out", out / "index.html")
    compare([f.relative_to(PUBLISHED) for f in sorted((PUBLISHED / "real").glob("*"))])
    compare(
        ["real_statistics.json", "real_removal.json", "real_removal.csv", "index.html"]
    )
    if git("status", "--porcelain"):
        raise ValueError("checkout modified")
    (out / "receipt.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    print("verified", len(report["matched"]), "files")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seedfile", type=Path, required=True)
    p.add_argument("--workers", type=int, default=12)
    args = p.parse_args()
    run(args.out.resolve(), args.seedfile.resolve(), args.workers)
