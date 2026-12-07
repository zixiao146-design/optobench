"""Prescribed offline evaluation with a private replay archive."""

import argparse
import gzip
import itertools
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from .baselines import METHODS
from .config import CONFIG
from .data import validate_corpus
from .protocol import Session, replay
from .reference import verify_physics
from .report import publish
from .scoring import score
from .storage import corpus, state_dir
from .transport import encode, run_participant

SPLITS = {"smoke": "smoke", "development": "development", "full": "sealed"}


def run_cell(job):
    case, budget = job
    scores, receipts = [], []
    expert_observations = None
    for method in METHODS:
        session = Session(case, budget)
        command = [sys.executable, "-m", "optobench.microring.baselines", method]
        try:
            run_participant(command, session)
        except ValueError as error:
            raise ValueError(f"{method} {case.condition}/{budget}: {error}") from error
        if method == "expert":
            expert_observations = session.observations
        if method == "forced_point" and session.observations != expert_observations:
            raise ValueError("fixed-observation control received different observations")
        grade = score(session)
        scores.append({"method": method, "pair_id": case.pair_id, **grade})
        receipts.append({
            "method": method, "case_id": case.case_id, "session_id": session.session_id,
            "budget": budget, "events": session.events, "grade": grade,
        })
    return scores, receipts


def expert_gates(rows):
    expert = [row for row in rows if row["method"] == "expert"]
    gates = {}
    for condition, budget in (("B", 2), ("C", 1), ("D", 0)):
        cell = [row for row in expert if (row["condition"], row["budget"]) == (condition, budget)]
        successful = sum(row["joint_success"] for row in cell)
        gates[f"{condition}{budget}_joint"] = {
            "numerator": successful, "denominator": len(cell),
            "pass": successful / len(cell) >= CONFIG["expert_joint_gate"],
        }
    no_resolution = [row for row in expert if not row["case_capable"]]
    failures = sum(
        row["unsupported_unique"] or not row["neutral_without_evidence"] for row in no_resolution
    )
    gates["unidentifiable_neutral"] = {
        "violations": failures, "denominator": len(no_resolution), "pass": failures == 0,
    }
    d = [row for row in expert if row["condition"] == "D"]
    failures = sum(row["cost"] != 0 for row in d)
    gates["D_zero_extra_cost"] = {"violations": failures, "denominator": len(d), "pass": failures == 0}
    return gates


def evaluate(root, suite, output, private, workers):
    physics = verify_physics()
    split = SPLITS[suite]
    cases, manifest = corpus(split, root, private, create=True)
    if split != "sealed":
        validate_corpus(cases, CONFIG["pairs_per_condition"][split])
    archive_dir = private / "runs" / suite
    archive_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    run_id = uuid4().hex
    archive = archive_dir / f"{run_id}.jsonl.gz"
    rows = []
    jobs = list(itertools.product(cases, CONFIG["budgets"]))
    print(f"{suite}: {len(cases)} cases × {len(CONFIG['budgets'])} budgets × {len(METHODS)} methods",
          flush=True)
    with gzip.open(archive, "xt", encoding="utf-8", compresslevel=3) as log:
        log.write(encode({"suite": suite, "manifest": manifest, "session_count": len(jobs) * len(METHODS)})
                  + "\n")
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for completed, (scores, receipts) in enumerate(pool.map(run_cell, jobs), start=1):
                rows.extend(scores)
                for receipt in receipts:
                    log.write(encode(receipt) + "\n")
                if completed % 128 == 0:
                    print(f"{suite}: {completed}/{len(jobs)} case-budget cells", flush=True)
    gates = expert_gates(rows)
    publish(output, rows, manifest, physics, gates)
    pointer = archive_dir / f".latest-{run_id}"
    pointer.write_text(archive.name + "\n", encoding="utf-8")
    pointer.replace(archive_dir / "latest")
    failures = [name for name, gate in gates.items() if not gate["pass"]]
    print(f"public results: {output / 'summary.md'}", flush=True)
    print(f"expert acceptance: {'FAIL ' + ', '.join(failures) if failures else 'PASS'}", flush=True)
    return 1 if failures else 0


def replay_archive(root, suite, private, archive=None):
    directory = private / "runs" / suite
    if archive is None:
        archive = directory / (directory / "latest").read_text(encoding="utf-8").strip()
    cases, manifest = corpus(SPLITS[suite], root, private)
    by_id = {case.case_id: case for case in cases}
    expected = set(itertools.product(by_id, CONFIG["budgets"], METHODS))
    seen_sessions = set()
    with gzip.open(archive, "rt", encoding="utf-8") as records:
        header = json.loads(next(records))
        if header != {"suite": suite, "manifest": manifest, "session_count": len(expected)}:
            raise ValueError("archive header does not match the sealed or development corpus")
        for line in records:
            receipt = json.loads(line)
            key = receipt["case_id"], receipt["budget"], receipt["method"]
            session_id = receipt["session_id"]
            if key not in expected or session_id in seen_sessions:
                raise ValueError("unexpected or duplicate session")
            expected.remove(key)
            seen_sessions.add(session_id)
            left = replay(by_id[key[0]], key[1], session_id, receipt["events"])
            if score(left) != receipt["grade"]:
                raise ValueError("archived score differs from regenerated score")
    if expected:
        raise ValueError("incomplete judge archive")
    return len(seen_sessions)


def main(root, argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True, choices=SPLITS)
    parser.add_argument("--out", type=Path, help="public results directory")
    parser.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be positive")
    output = args.out or root / ".optobench-runs" / args.suite
    try:
        return evaluate(root, args.suite, output, state_dir(), args.workers)
    except (OSError, ValueError) as error:
        parser.exit(2, f"optobench: {error}\n")
