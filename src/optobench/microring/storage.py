"""Frozen source manifest, sealed corpus and judge-only submission bindings."""

import hashlib
import json
import os
import secrets
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from .config import CONFIG, CONDITIONS, PROTOCOL
from .data import Case, development, generate_pairs, validate_corpus
from .transport import encode

FREEZE_PATH = Path("benchmarks/microring/freeze.json")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def state_dir():
    base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    return Path(os.environ.get("OPTOBENCH_JUDGE_DIR", base / "optobench/microring-v0.1"))


def source_manifest(root):
    files = [
        root / "pyproject.toml",
        root / "docs/microring.md",
        root / "docs/protocol.md",
        root / "benchmarks/microring/run.py",
        root / "examples/third_party.py",
        *sorted((root / "src/optobench").rglob("*.py")),
        root / "src/optobench/microring/config.json",
    ]
    return {
        "protocol": PROTOCOL,
        "baseline_version": CONFIG["baseline_version"],
        "sha256": {str(path.relative_to(root)): digest(path.read_bytes()) for path in files},
    }


def save_freeze(root):
    manifest = source_manifest(root)
    with (root / FREEZE_PATH).open("x", encoding="utf-8") as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    return digest((root / FREEZE_PATH).read_bytes())


def verify_freeze(root):
    data = (root / FREEZE_PATH).read_bytes()
    manifest = json.loads(data)
    if manifest != source_manifest(root):
        raise ValueError("working source differs from the freeze manifest")
    package = Path(__file__).resolve().parents[1]
    for name, expected in manifest["sha256"].items():
        if name.startswith("src/optobench/"):
            actual = package / Path(name).relative_to("src/optobench")
            if digest(actual.read_bytes()) != expected:
                raise ValueError(f"installed package differs from freeze: {name}; reinstall it")
    return digest(data)


def write_new_json(path, record):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        try:
            file.write((encode(record) + "\n").encode())
            file.close()
            os.link(temp, path)
        finally:
            temp.unlink()


def corpus(split, root, private, create=False):
    if split in ("development", "smoke"):
        cases = development(split)
        meta = {
            "protocol": PROTOCOL, "split": split, "conditions": list(CONDITIONS),
            "pairs_per_condition": CONFIG["pairs_per_condition"][split], "case_count": len(cases),
            "dataset_sha256": digest(encode([asdict(case) for case in cases]).encode()),
        }
        return cases, meta
    if split != "sealed":
        raise ValueError("unknown split")
    freeze = verify_freeze(root)
    filename = private / "sealed.json"
    if create and not filename.exists():
        cases = generate_pairs(CONFIG["pairs_per_condition"]["sealed"], secrets.randbits(256))
        validate_corpus(cases, CONFIG["pairs_per_condition"]["sealed"])
        if {case.pair_id for case in cases} & {case.pair_id for case in development()}:
            raise ValueError("split overlap")
        try:
            write_new_json(filename, {"freeze_sha256": freeze, "cases": [asdict(case) for case in cases]})
        except FileExistsError:
            pass  # A concurrent judge has already sealed this version.
    data = filename.read_bytes()
    record = json.loads(data)
    if record["freeze_sha256"] != freeze:
        raise ValueError("sealed corpus belongs to another freeze; use that version's checkout")
    cases = tuple(Case(**row) for row in record["cases"])
    validate_corpus(cases, CONFIG["pairs_per_condition"]["sealed"])
    return cases, {
        "protocol": PROTOCOL, "split": split, "conditions": list(CONDITIONS),
        "pairs_per_condition": CONFIG["pairs_per_condition"]["sealed"], "case_count": len(cases),
        "freeze_sha256": freeze, "dataset_sha256": digest(data),
    }


def bind(private, session, split, manifest):
    write_new_json(private / "sessions" / f"{session.session_id}.json", {
        "split": split, "case_id": session.case.case_id, "budget": session.budget,
        "dataset_sha256": manifest["dataset_sha256"],
        "transcript_sha256": digest(encode(session.events).encode()),
    })


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(encode(row) + "\n")


def read_jsonl(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]
