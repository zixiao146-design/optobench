"""Score a new real-chip cohort with distinct E1 and direction-only losses."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .. import scores
from ..acquire import HERE, atomic
from ..binding import digest
from .intake import SCHEMA
from .run_r1 import observations, wire_state


def verified_binding(bound, expected_binding):
    binding_bytes = (bound / "binding.json").read_bytes()
    binding_sha = hashlib.sha256(binding_bytes).hexdigest()
    binding = json.loads(binding_bytes)
    evidence_files = {"evidence": "evidence-manifest.json", "intake": "intake-report.json"}
    is_intake = (binding.get("schema") == SCHEMA or "purpose" in binding or
                 any((bound / name).exists() for name in evidence_files.values()))
    if is_intake and expected_binding is None:
        raise ValueError("R1 intake requires --expected-binding from the pre-run intake receipt")
    if expected_binding is not None and binding_sha != expected_binding:
        raise ValueError("binding.json differs from the pre-run SHA-256")
    metadata = {}
    if expected_binding is not None:
        metadata["binding_sha256"] = binding_sha
    if is_intake:
        purpose = binding.get("purpose")
        if binding.get("schema") != SCHEMA or purpose not in ("prospective", "synthetic-format-fixture"):
            raise ValueError("unsupported intake schema or purpose in binding.json")
        for key, filename in evidence_files.items():
            artifact = scores.read(bound / filename)
            if digest(artifact) != binding[key] or artifact.get("purpose") != purpose or artifact.get("schema") != SCHEMA:
                raise ValueError(f"{filename} differs from the pre-run intake")
        metadata["purpose"] = purpose
    if not binding["inputs"]:
        raise ValueError("zero admitted inputs; no cohort scores can be calculated")
    return binding, metadata


def verify_prospective_run(runs, binding, metadata):
    marker = runs / "run.json"
    if not marker.is_file():
        raise ValueError("scoring a registered run requires the R1 runner's run.json receipt")
    expected = {"schema": SCHEMA, **metadata, "model": scores.read(HERE / "freeze.json")["model"]}
    if scores.read(marker) != expected:
        raise ValueError("run.json differs from the intake receipt or frozen model")
    if {p.name for p in runs.iterdir()} - {"run.json", "run.lock"} != binding["inputs"].keys():
        raise ValueError("run directory differs from the admitted roster")
    for uid, input_hash in binding["inputs"].items():
        folder = runs / uid
        hashes = wire_state(folder)
        group_path = folder / "group.json"
        if len(hashes) != 4 or not group_path.is_file():
            raise ValueError(f"incomplete first-wire ledger: {uid}")
        group = scores.read(group_path)
        if group.get("wire_sha256") != hashes or group.get("input") != input_hash:
            raise ValueError(f"completed ledger differs from the admitted input or first wires: {uid}")
        for qarm, arms in (("Qold", ("Qold", "Rold", "Min")), ("Qextra", ("Qextra", "Rextra"))):
            request_hash = scores.read(folder / (qarm + ".intent.json"))["sha256"]
            if any(group["arms"][arm]["packet_sha256"] != request_hash for arm in arms):
                raise ValueError(f"terminal submissions do not match the first request: {uid}/{qarm}")


def direction_summary(mapping, inputs, sessions, original):
    # In the conditional panel every valid forced decision is judged on its physical
    # direction alone. Omit sufficiency from this loss while retaining the frozen
    # confidence ranking, tie convention, weights and whole-chip bootstrap.
    eligible = [row for row in mapping if row["id"] in inputs and row["window_role"] == "fixed_power"
                and row["kind"] == "systematic" and row["branch_gold"] is not None]
    if all(row["sufficiency"] is not False for row in eligible):
        return original
    panel = {row["id"]: {**row, "sufficiency": None, "answers": {}} for row in eligible}
    with sessions.open(newline="") as stream:
        for item in csv.DictReader(stream):
            uid, arm = item["id"], item["arm"]
            if uid in panel and arm in ("Qold", "Rold"):
                valid = item["valid"] == "True"
                panel[uid]["answers"][arm] = {
                    "valid": valid, "p_under": float(item["p_under"]) if valid else None,
                }
    return scores.compare(list(panel.values()), "E1")


def score(bound, runs, out, *, expected_binding=None):
    """Publish a complete R1 score in a new directory, preserving the frozen release."""
    bound, runs, out = Path(bound), Path(runs), Path(out).resolve()
    if out.is_relative_to(HERE / "results"):
        raise ValueError("choose an R1 output directory outside the frozen results")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise FileExistsError("choose a new or empty R1 score directory")
    binding, metadata = verified_binding(bound, expected_binding)
    purpose = metadata.get("purpose")
    # Score-only synthetic submissions have no runner ledger. A recorded first
    # request always belongs to a registered run, even after loss of its marker.
    registered_fixture = purpose == "synthetic-format-fixture" and (
        (runs / "run.json").exists() or (runs / "run.lock").exists() or any(runs.glob("*/Qold.intent.json"))
    )
    if purpose == "prospective" or registered_fixture:
        verify_prospective_run(runs, binding, metadata)
        observations(bound, expected_binding, purpose)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "score"
        result = scores.score(bound, runs, stage)
        mapping = scores.read(bound / "map.json")
        if scores.read(bound / "binding.json") != binding or digest(mapping) != binding["mapping"]:
            raise ValueError("judge binding or map changed while scoring")
        result["direction_only"] = direction_summary(mapping, binding["inputs"], stage / "sessions.csv",
                                                     result["direction_only"])
        result["scoring_revision"] = "real-chips-r1"
        result.update(metadata)
        flags = ({"id": row["id"], "independent_negative": row["independent_negative"]}
                 for row in mapping if row["id"] in binding["inputs"])
        scores.csv_out(stage / "negative-eligibility.csv", flags, ["id", "independent_negative"])
        atomic(stage / "summary.json", result)
        stage.replace(out)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bound", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-binding", help="SHA-256 of binding.json retained before participant runs")
    args = parser.parse_args()
    result = score(args.bound, args.runs, args.out, expected_binding=args.expected_binding)
    print(json.dumps({k: result[k] for k in ("scoring_revision", "purpose", "binding_sha256", "sessions", "legal")
                      if k in result}))
