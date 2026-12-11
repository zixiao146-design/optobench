"""Count unique branch verdicts submitted alongside an exact probability tie."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

from .public_statistics import RESULTS

ARMS = ("Qold", "Rold", "Qextra", "Rextra")


def counts(rows):
    totals = {arm: dict(windows=0, valid=0, unique=0, tied_unique=0) for arm in ARMS}
    panels = {arm: set() for arm in ARMS}
    for row in rows:
        arm = row["arm"]
        if row["role"] != "fixed_power" or arm not in totals:
            continue
        if row["id"] in panels[arm]:
            raise ValueError(f"duplicate {arm} observation {row['id']}")
        panels[arm].add(row["id"])
        total = totals[arm]
        total["windows"] += 1
        if row["valid"] == "False":
            continue
        if row["valid"] != "True":
            raise ValueError(f"invalid submission status for {row['id']}")
        total["valid"] += 1
        if row["verdict"] in ("over", "under"):
            total["unique"] += 1
            total["tied_unique"] += Fraction(row["p_under"]) == Fraction(1, 2)
    if any(panel != panels["Qold"] for panel in panels.values()):
        raise ValueError("the four arms have different fixed-power windows")
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=Path, default=RESULTS / "sessions.csv")
    args = parser.parse_args()
    with args.sessions.open(newline="", encoding="utf-8") as source:
        print(json.dumps(counts(csv.DictReader(source)), indent=2))


if __name__ == "__main__":
    main()
