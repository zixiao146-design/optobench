"""Recount R1 results from public CSVs, using exact rational coverage weights."""
import argparse
import json
from pathlib import Path

from . import public_statistics


def recount(root, out):
    root, out = Path(root), Path(out)
    if out.resolve().is_relative_to(public_statistics.RESULTS):
        raise ValueError("choose a recount directory outside the frozen results")
    return public_statistics.recount(root, out, separate_direction_loss=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=public_statistics.RESULTS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(recount(args.results, args.out), sort_keys=True))
