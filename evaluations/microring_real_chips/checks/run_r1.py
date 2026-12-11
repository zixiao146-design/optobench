"""Run the frozen five-arm participant on a receipt-bound prospective intake."""
import argparse
import fcntl
import hashlib
import json
import re
import time
from pathlib import Path

from benchmarks.microring_v02.common import file_digest, json_digest
from evaluations.microring_qwen.experiment import identity
from ..acquire import HERE, atomic
from ..binding import digest
from ..participant import evaluate
from .intake import SCHEMA


def observations(bound, expected_binding, purpose):
    raw = (bound / "binding.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_binding:
        raise ValueError("binding.json differs from the pre-run SHA-256")
    binding = json.loads(raw)
    if binding.get("schema") != SCHEMA or binding.get("purpose") != purpose:
        raise ValueError(f"run requires a {purpose} R1 intake")
    roster = binding["inputs"]
    if not roster or any(not re.fullmatch("[a-f0-9]{20}", uid) for uid in roster):
        raise ValueError("empty or invalid admitted roster")
    inputs = bound / "inputs"
    if {p.name for p in inputs.iterdir()} != {uid + ".json" for uid in roster}:
        raise ValueError("observation directory differs from admitted roster")
    cases = {}
    for uid in sorted(roster):
        observation = json.loads((inputs / (uid + ".json")).read_bytes())
        if digest(observation) != roster[uid]:
            raise ValueError(f"observation digest differs for {uid}")
        if set(observation) != {"start", "paid"} or observation["start"]["case_id"] != uid:
            raise ValueError(f"invalid participant-facing observation for {uid}")
        cases[uid] = observation
    return cases


def wire_state(folder):
    """An intent with unknown outcome must never lead to a replacement request."""
    hashes = {}
    for arm in ("Qold", "Qextra"):
        intent = folder / (arm + ".intent.json")
        reply = folder / (arm + ".json")
        if not intent.exists():
            if reply.exists():
                raise ValueError(f"first reply has no intent: {folder.name}/{arm}")
            continue
        if arm == "Qextra" and not hashes:
            raise ValueError(f"missing earlier first request: {folder.name}/Qold")
        record = json.loads(intent.read_bytes())
        checksum = json_digest(record["request"])
        if checksum != record["sha256"]:
            raise ValueError(f"first request digest differs: {folder.name}/{arm}")
        hashes[intent.name] = file_digest(intent)
        # With an intent but no reply, frozen exchange records an unknown outcome
        # without issuing that request again. Other, unattempted arms may proceed.
        if reply.exists():
            if checksum != json.loads(reply.read_bytes())["sha256"]:
                raise ValueError(f"request and first reply do not match: {folder.name}/{arm}")
            hashes[reply.name] = file_digest(reply)
    return hashes


def run(bound, runs, expected_binding, *, purpose="prospective"):
    bound, runs = Path(bound).resolve(), Path(runs).resolve()
    if runs.is_relative_to(bound) or bound.is_relative_to(runs) or runs.is_relative_to(HERE / "results"):
        raise ValueError("choose a dedicated run directory separate from the intake and frozen results")
    if purpose not in ("prospective", "synthetic-format-fixture"):
        raise ValueError("unknown intake purpose")
    cases = observations(bound, expected_binding, purpose)
    frozen_model = json.loads((HERE / "freeze.json").read_bytes())["model"]
    metadata = {"schema": SCHEMA, "purpose": purpose, "binding_sha256": expected_binding,
                "model": frozen_model}
    runs.mkdir(parents=True, exist_ok=True)
    with (runs / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = runs / "run.json"
        contents = {p.name for p in runs.iterdir()} - {"run.lock"}
        if marker.exists():
            if json.loads(marker.read_bytes()) != metadata or contents - {"run.json"} - cases.keys():
                raise ValueError("run directory does not match the intake receipt and roster")
        elif contents:
            raise ValueError("existing runs have no pre-run receipt")
        else:
            atomic(marker, metadata)

        wires = {uid: wire_state(runs / uid) for uid in cases}
        for uid, hashes in wires.items():
            group_file = runs / uid / "group.json"
            if group_file.exists():
                group = json.loads(group_file.read_bytes())
                if (len(hashes) != 4 or group["wire_sha256"] != hashes
                        or group["input"] != digest(cases[uid])):
                    raise ValueError(f"completed ledger changed: {uid}")
        needs_model = any("Qextra.intent.json" not in hashes for hashes in wires.values())
        if needs_model and identity() != frozen_model:
            raise ValueError("Ollama identity differs from the frozen model")

        for i, (uid, observation) in enumerate(cases.items()):
            folder = runs / uid
            group_file = folder / "group.json"
            started = time.monotonic()
            arms = evaluate(observation, folder, bool(i % 2), replay=len(wires[uid]) == 4)
            if group_file.exists():
                if digest(arms) != digest(json.loads(group_file.read_bytes())["arms"]):
                    raise ValueError(f"replayed terminal submissions differ: {uid}")
            else:
                atomic(group_file, {"input": digest(observation), "arms": arms,
                                    "seconds": round(time.monotonic() - started, 6),
                                    "wire_sha256": wire_state(folder)})
    return {**metadata, "groups": len(cases)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bound", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--expected-binding", required=True, help="SHA-256 retained before participant runs")
    args = parser.parse_args()
    print(json.dumps(run(args.bound, args.runs, args.expected_binding), indent=2))
