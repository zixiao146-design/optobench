"""Remove the exact R1 blocks and guards without respending the deleted readings."""

import argparse
import csv
import gzip
from pathlib import Path

import numpy as np

from benchmarks.microring_v02.measurements import roles
from .analysis import binary, continuous
from .experiment import fixed, registered
from .matrix import SEEDS, SIZES, STATE, PUBLIC, save, verify
from .simulation import X, generate
from .sampling import permitted


def run(stage, seedfile, source, out):
    if stage == "sealed":
        seed = seedfile.read_bytes()
        verify(seed)
        key = int.from_bytes(seed, "big")
    else:
        key = SEEDS[stage]
    with gzip.open(source / (stage + ".csv.gz"), "rt") as f:
        ref = [r for r in csv.DictReader(f) if r["method"] == "M0"]
    assert len(ref) == SIZES[stage]
    grids = {}
    for n, idx in [(49, fixed("M1", 49)), (1025, np.arange(len(X)))]:
        grids[f"{n}-full"] = idx
        grids[f"{n}-blocks"] = np.intersect1d(idx, roles(X, 0)[0])
        grids[f"{n}-guard"] = np.intersect1d(idx, permitted(X))
    grids["M0"] = fixed("M0", 49)
    out.mkdir(parents=True, exist_ok=True)
    matches = {k: [] for k in grids}
    with (out / (stage + "-removal.csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["group", *grids])
        for i, row in enumerate(ref):
            if row["eligible"] != "1":
                continue
            frame = generate(key, i)
            assert frame.metadata["group"] == row["group"]
            for name, idx in grids.items():
                matches[name].append(
                    registered(
                        X[idx],
                        frame.observed[idx],
                        frame.centers,
                        frame.metadata["resolution"],
                    )
                )
            assert matches["M0"][-1] == int(row["visible"])
            w.writerow([row["group"], *[v[-1] for v in matches.values()]])
    changes = {}
    for path in (
        ["49-full", "49-blocks", "49-guard", "M0"],
        ["1025-full", "1025-blocks", "1025-guard", "M0"],
        ["1025-full", "49-full"],
    ):
        for a, b in zip(path, path[1:]):
            d = np.subtract(matches[b], matches[a])
            changes[a + "_" + b] = dict(
                **continuous(d), gained=int(np.sum(d == 1)), lost=int(np.sum(d == -1))
            )
    result = dict(
        counts={k: dict(**binary(v), points=len(grids[k])) for k, v in matches.items()},
        changes=changes,
    )
    save(out / (stage + "-removal.json"), result)
    print(
        stage, {k: (v["k"], v["n"], v["points"]) for k, v in result["counts"].items()}
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "sealed"))
    parser.add_argument("--seedfile", type=Path, default=STATE / "sealed.seed")
    parser.add_argument("--source", type=Path, default=PUBLIC)
    parser.add_argument("--out", type=Path, default=PUBLIC)
    a = parser.parse_args()
    run(a.stage, a.seedfile, a.source, a.out)
