"""Rebuild the public study or replay read-only private evidence. No service calls."""

import argparse
from pathlib import Path
import subprocess
import sys
import time
import tempfile
import json
from .common import RESULTS, HERE, ROOT, sha, require, report

PKG = __package__
FROZEN = "2d3fcc6dad894fd9d42d6f0723be3421c10c9e9c"


def review(target, private=False, plots=False, workers=12):
    require(
        not target.exists() or not list(target.iterdir()),
        "need empty receipt directory",
    )
    target.mkdir(exist_ok=True, parents=True)
    timings = {}

    def execute(name, *args):
        start = time.monotonic()
        command = [sys.executable, "-m", PKG + "." + name, *map(str, args)]
        response = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, text=True)
        if response.returncode:
            print(response.stdout)
            response.check_returncode()
        elapsed = round(time.monotonic() - start, 3)
        key = name + ("-" + str(args[0]) if name == "matrix" else "")
        timings[key] = elapsed
        print(key, elapsed, "s", flush=True)

    def verify(old, new):
        require(new.is_file() and old.is_file(), f"Missing {new} or {old}")
        expected = sha(old)
        require(expected == sha(new), f"Mismatch in {new}")
        return expected

    frozen_file = subprocess.check_output(
        [
            "git",
            "show",
            FROZEN + ":" + (HERE / "freeze.json").relative_to(ROOT).as_posix(),
        ],
        cwd=ROOT,
    )
    require(
        frozen_file == (HERE / "freeze.json").read_bytes(), "wrong protocol version"
    )
    for rel, expected in json.loads(frozen_file)["protocol"].items():
        require(sha(HERE / rel) == expected, f"frozen file changed {rel}")
    if private:
        execute("lock", "verify")
        for stage in ("development", "sealed"):
            execute(
                "matrix", stage, "--recompute", "--out", target, "--workers", workers
            )
        execute("blind", "score", "--out", target)
        execute("audit", "--out", target)
        execute("showcase", "--out", target)
    source = target if private else RESULTS
    execute("independent", "--input", source, "--out", target / "independent.json")
    execute("analysis", "--input", source, "--out", target)
    execute("diagnostics", "--input", source, "--out", target)
    execute(
        "viewer",
        "--showcase",
        source / "showcase.jsonl.gz",
        "--out",
        target / "index.html",
    )
    if plots:
        execute("figures", "--source", source, "--out", target / "figures")
    files = {}
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(target)
        old = (HERE if relative.parts[0] == "figures" else RESULTS) / relative
        files[str(relative)] = verify(old, path)
    recorded = HERE / "verification.json"
    if recorded.is_file():
        for rel, expected in json.loads(recorded.read_text())["hashes"].items():
            require(sha(HERE / rel) == expected, f"recorded hash mismatch {rel}")
    result = dict(
        private=private, freeze=FROZEN, plots=plots, seconds=timings, matched=files
    )
    report(target / "receipt.json", result)
    print("Matched", len(files), "files. Receipt", target / "receipt.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private", action="store_true")
    p.add_argument("--plots", action="store_true")
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    review(
        args.out.resolve()
        if args.out
        else Path(tempfile.mkdtemp(prefix="optobench-r3-")),
        args.private,
        args.plots,
        args.workers,
    )
