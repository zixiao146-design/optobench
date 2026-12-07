"""Versioned inputs and atomic local judge storage."""

import hashlib
import json
import os
from pathlib import Path
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG = json.loads((HERE / "setup.json").read_text(encoding="utf-8"))
STATE = Path(os.environ.get("OPTOBENCH_V02_STATE", ROOT / ".optobench-v02")).resolve()
PUBLIC = HERE / "results"
FROZEN = HERE / "freeze.json"
PROTOCOL = CONFIG["protocol"]


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def json_digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def file_digest(path, algorithm="sha256"):
    with path.open("rb") as source:
        return hashlib.file_digest(source, algorithm).hexdigest()


def atomic(path, writer, *, private=False):
    path.parent.mkdir(exist_ok=True, parents=True)
    handle, name = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    os.close(handle)
    temp = Path(name)
    try:
        writer(temp)
        temp.chmod(0o600 if private else 0o644)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, obj, private=False):
    atomic(path, lambda out: out.write_text(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + "\n",
        encoding="utf-8"), private=private)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_hashes():
    paths = [
        *(path for path in HERE.glob("*.py") if path.name != "plots.py"), HERE / "setup.json", HERE / "requirements.txt", HERE / "sources.json",
        ROOT / "docs/v0.2/protocol.md", ROOT / "docs/v0.2/data-card.md", ROOT / "examples/microring_v02.py",
    ]
    return {str(p.relative_to(ROOT)): file_digest(p) for p in sorted(paths)}


def frozen_spec():
    spec = read_json(FROZEN)
    if spec["source_sha256"] != source_hashes() or spec["config"] != CONFIG:
        raise RuntimeError("v0.2 冻结文件与当前代码、配置或协议不一致")
    return spec
