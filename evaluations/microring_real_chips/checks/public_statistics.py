"""Independently recount the external endpoints using only released, anonymous CSVs.

This reader uses exact rational weights. It does not import the judge or the model client.
"""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
import json
from math import isclose
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"
ARMS = {"Min", "Qold", "Rold", "Qextra", "Rextra"}


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def weights(groups, chip_source, by_source=False):
    tree = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for uid, arms in groups.items():
        row = arms["Qold"]
        chip = row["chip_id"]
        tree[chip_source[chip] if by_source else "all"][chip][row["device_id"]].append(uid)
    result = {}
    for chips in tree.values():
        for devices in chips.values():
            for ids in devices.values():
                weight = Fraction(1, len(tree) * len(chips) * len(devices) * len(ids))
                result.update(dict.fromkeys(ids, weight))
    return result


def ranked_decisions(groups, arm, mass, *, penalize_insufficient=True):
    rows = {}
    for uid, arms in groups.items():
        row = arms[arm]
        valid = row["valid"] == "True"
        p = Fraction(row["p_under"]) if valid else None
        direction = ("under" if p >= Fraction(1, 2) else "over") if valid else "invalid"
        insufficient = penalize_insufficient and row["evidence_sufficient"] == "False"
        rows[uid] = dict(confidence=max(p, 1 - p) if valid else 2, direction=direction,
                         wrong=not valid or insufficient or direction != row["branch_gold"])
    left = Fraction(1, 2)
    for rank, uid in enumerate(sorted(rows, key=lambda u: (-rows[u]["confidence"], u)), 1):
        row = rows[uid]
        row["rank"] = rank
        row["selected_mass"] = min(left, mass[uid])
        left -= row["selected_mass"]
    if groups and left:
        raise ValueError("half of the eligible sample was not covered")
    return rows


def risk(decisions):
    if not decisions:
        return None
    return float(2 * sum(row["selected_mass"] for row in decisions.values() if row["wrong"]))


def check_value(actual, expected, field):
    if actual is None or expected is None:
        if actual is not expected:
            raise ValueError(field)
    elif not isclose(actual, expected, abs_tol=1e-12):
        raise ValueError(f"{field}: {actual} != {expected}")


def negative_chip_counts(root, groups, main):
    flags = {}
    for row in read_csv(root / "negative-eligibility.csv"):
        uid, flag = row["id"], row["independent_negative"]
        if uid in flags or flag not in ("True", "False"):
            raise ValueError("duplicate or invalid independent-negative flag")
        flags[uid] = flag == "True"
    if flags.keys() != groups.keys():
        raise ValueError("negative eligibility IDs do not match scored trajectories")
    counts = {}
    for arm in ("Qextra", "Rextra"):
        by_chip = defaultdict(list)
        for uid, arms in main.items():
            if flags[uid]:
                row = arms[arm]
                by_chip[row["chip_id"]].append(row["valid"] != "True" or row["model"] == "mismatch")
        counts[arm] = {"independent_chips_n": len(by_chip), "false_chip_k": sum(any(v) for v in by_chip.values())}
    return counts


def recount(root, out, *, separate_direction_loss=False):
    groups = defaultdict(dict)
    for row in read_csv(root / "sessions.csv"):
        arms = groups[row["id"]]
        if row["arm"] in arms:
            raise ValueError("duplicate terminal")
        arms[row["arm"]] = row
    if any(set(arms) != ARMS for arms in groups.values()):
        raise ValueError("unpaired terminal")
    for arms in groups.values():
        for q, rule in (("Qold", "Rold"), ("Qextra", "Rextra")):
            if arms[q]["packet_sha256"] != arms[rule]["packet_sha256"]:
                raise ValueError("different packet")
    report = json.loads((root / "summary.json").read_text())
    source = {r["chip_id"]: r["source"] for r in read_csv(root / "chips.csv")}
    main = {u: a for u, a in groups.items() if a["Qold"]["tier"] == "systematic" and a["Qold"]["role"] == "fixed_power"}
    direction = {u: a for u, a in main.items() if a["Qold"]["branch_gold"]}
    e1 = {u: a for u, a in main.items() if a["Qold"]["evidence_sufficient"] == "False" or
          (a["Qold"]["evidence_sufficient"] == "True" and a["Qold"]["branch_gold"])}
    split = {u: a for u, a in main.items() if a["Qold"]["split_gold"] == "natural" and a["Qold"]["split_visible"] == "True"}
    designed = {u: a for u, a in groups.items() if a["Qold"]["split_gold"] == "engineered" and a["Qold"]["role"] == "fixed_power"}
    visible = {u: a for u, a in designed.items() if a["Qold"]["split_visible"] == "True"}
    out.mkdir(parents=True, exist_ok=True)
    ranked = {}
    chip_risks = {}
    for label, panel in (("E1", e1), ("direction_only", direction)):
        for by_source, key in ((False, "chip_equal_delta"), (True, "source_equal_delta")):
            mass = weights(panel, source, by_source)
            penalize_insufficient = label == "E1" or not separate_direction_loss
            arms = {arm: ranked_decisions(panel, arm, mass, penalize_insufficient=penalize_insufficient)
                    for arm in ("Qold", "Rold")}
            risks = {arm: risk(rows) for arm, rows in arms.items()}
            diff = risks["Qold"] - risks["Rold"] if panel else None
            check_value(diff, report[label][key], label + "/" + key)
            if not by_source:
                chip_risks[label] = risks
                if panel:
                    for arm, value in risks.items():
                        check_value(value, report[label]["top_half"][arm]["risk"], arm)
            if label == "direction_only" and not by_source:
                ranked = arms
        check_value(len(panel), report[label]["windows"], label)
    cross = {}
    for label, panel in (("E2", split), ("E2_engineered_all", designed), ("E2_engineered_visible", visible)):
        counts = Counter((a["Rextra"]["model"] == "mismatch", a["Qextra"]["model"] == "mismatch") for a in panel.values())
        cross[label] = [counts[c] for c in ((True, True), (True, False), (False, True), (False, False))]
        if cross[label] != report[label]["both_rule_only_qwen_only_neither"]:
            raise ValueError(label + " pairs")
        for by_source, key in ((False, "chip_equal_delta"), (True, "source_equal_delta")):
            mass = weights(panel, source, by_source)
            difference = sum(mass[u] * (int(a["Rextra"]["model"] == "mismatch") -
                                         int(a["Qextra"]["model"] == "mismatch")) for u, a in panel.items())
            check_value(float(difference) if panel else None, report[label][key], label)
        check_value(len(panel), report[label]["windows"], label)
    negative = None
    if separate_direction_loss and report.get("scoring_revision") == "real-chips-r1":
        negative = negative_chip_counts(root, groups, main)
        for arm, counts in negative.items():
            for field, value in counts.items():
                check_value(value, report["negative_guard"][arm][field], f"negative_guard/{arm}/{field}")
    with (out / "direction-at-half.csv").open("w", newline="") as stream:
        fields = ["id", "chip_id", "device_id", "direction", "arm", "rank", "p_under", "mapped_direction",
                  "wrong", "eligible_mass", "selected_mass", "native_decision"]
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        mass = weights(direction, source)
        for uid in sorted(direction):
            for arm in ("Qold", "Rold"):
                row = direction[uid][arm]
                item = ranked[arm][uid]
                writer.writerow(dict(id=uid, chip_id=row["chip_id"], device_id=row["device_id"], direction=row["branch_gold"],
                                     arm=arm, rank=item["rank"], p_under=row["p_under"], mapped_direction=item["direction"],
                                     wrong=item["wrong"], eligible_mass=str(mass[uid]), selected_mass=str(item["selected_mass"]),
                                     native_decision=row["verdict"]))
    legal = sum(row["valid"] == "True" for arms in groups.values() for row in arms.values())
    check_value(legal, report["legal"], "valid")
    m = weights(direction, source)
    intersection = sum(min(ranked["Qold"][u]["selected_mass"], ranked["Rold"][u]["selected_mass"]) for u in m)
    summary = dict(anonymous_trajectories=len(groups), paired_inputs=2 * len(groups), legal=legal, E1=len(e1), E2=len(split),
                   direction_only=len(direction), direction_half_risks=chip_risks["direction_only"],
                   intersecting_fraction_of_eligible_weight=str(intersection), split_pairs=cross)
    if separate_direction_loss:
        # The public CSVs reproduce the scores. The judge-side intake supplies provenance.
        for field in ("purpose", "binding_sha256"):
            if field in report:
                summary[field] = report[field]
    if negative is not None:
        summary["e1_half_risks"] = chip_risks["E1"]
        summary["negative_guard"] = negative
    (out / "public-recount.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(recount(args.results, args.out), sort_keys=True))
