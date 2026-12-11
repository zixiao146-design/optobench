"""Check archived on-wire session boundaries and report actual local inference consumption."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from statistics import median

from ..acquire import HERE, STATE, atomic

FORBIDDEN = {"source", "src", "author", "member", "lab", "chip", "chip_id", "device_id", "parent",
             "split_gold", "branch_gold", "sufficiency", "split_visible", "independent_negative",
             "center_mhz", "selection", "phase_winding", "locator_index", "gold_basis", "repeat_member"}


def read(path):
    return json.loads(path.read_text())


def forbidden_keys(obj):
    if isinstance(obj, list):
        return set().union(*(forbidden_keys(v) for v in obj))
    if isinstance(obj, dict):
        return FORBIDDEN.intersection(obj).union(*(forbidden_keys(v) for v in obj.values()))
    return set()


def measure(out):
    config = read(HERE / "freeze.json")
    bound = STATE / "blind"
    runs = STATE / "runs"
    ids = sorted(read(bound / "binding.json")["inputs"])
    entries, orders = [], Counter()
    options = dict(seed=33091, temperature=0, num_ctx=16384, num_predict=160)
    for uid in ids:
        obs = read(bound / "inputs" / (uid + ".json"))
        arms = read(runs / uid / "group.json")["arms"]
        for arm, rule in (("Qold", "Rold"), ("Qextra", "Rextra")):
            wire = read(runs / uid / (arm + ".intent.json"))
            saved = read(runs / uid / (arm + ".json"))
            body = wire["request"]
            if body["model"] != config["model"]["model"] or body["options"] != options or body["think"] or body["stream"]:
                raise ValueError("different runtime configuration")
            if [m["role"] for m in body["messages"]] != ["system", "user"]:
                raise ValueError("extra turn in the session")
            view = json.loads(body["messages"][1]["content"])
            extra = ["appendix"] if arm == "Qextra" else []
            if set(view) != {"start", "paid", "templates", "remaining", "legal", "supplement", *extra}:
                raise ValueError("unregistered fields")
            if view["start"] != obs["start"] or view["start"]["case_id"] != uid or view["paid"] != obs["paid"]:
                raise ValueError("inference did not see the registered observation")
            if view["remaining"] != 0 or view["legal"] or forbidden_keys(view):
                raise ValueError("private metadata or unobserved action in participant input")
            encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
            fingerprints = {wire["sha256"], saved["sha256"], arms[arm]["packet_sha256"], arms[rule]["packet_sha256"]}
            if fingerprints != {hashlib.sha256(encoded).hexdigest()}:
                raise ValueError("model and rule packet hashes differ")
            order = list(view["templates"])
            if sorted(order) != ["over", "under"]:
                raise ValueError("missing candidate")
            orders[arm + "/" + order[0] + "-first"] += 1
            try:
                raw = json.loads(saved["raw"]) if saved["raw"] else {}
            except (ValueError, TypeError):
                raw = {}
            entries.append(dict(id=uid, arm=arm, input_hash=wire["sha256"], same_rule=rule, first=order[0],
                                prompt_tokens=raw.get("prompt_eval_count"), completion_tokens=raw.get("eval_count"),
                                seconds=saved["seconds"], done_reason=raw.get("done_reason"), error=arms[arm]["error"],
                                fit_failed=arms[arm]["fit_failed"], valid=arms[arm]["answer"] is not None))
    out.mkdir(parents=True, exist_ok=True)
    with (out / "wire-check.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, entries[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)
    tokens = [r["prompt_tokens"] for r in entries if r["prompt_tokens"] is not None]
    times = [r["seconds"] for r in entries if r["seconds"] is not None]
    summary = dict(sessions=len(ids), requests=len(entries), valid=sum(r["valid"] for r in entries),
                   fit_failed_trajectories=len({r["id"] for r in entries if r["fit_failed"]}),
                   order_counts=dict(sorted(orders.items())), prompt_count_n=len(tokens),
                   prompt_tokens_range=[min(tokens), max(tokens)] if tokens else [],
                   completion_tokens=sum(r["completion_tokens"] or 0 for r in entries),
                   duration_recorded_n=len(times), elapsed_seconds=sum(times),
                   median_seconds=median(times) if times else None,
                   ledger_bytes=sum(p.stat().st_size for p in runs.glob("*/*.json")),
                   errors=dict(Counter(r["error"] for r in entries if r["error"])),
                   reason=dict(sorted(Counter(r["done_reason"] or "unknown" for r in entries).items())))
    atomic(out / "wire-check.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    print(json.dumps(measure(parser.parse_args().out), sort_keys=True))
