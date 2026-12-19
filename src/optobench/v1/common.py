"""Versioned data conventions and crash-safe storage. Standard library only."""

from hashlib import sha256
from pathlib import Path
import json
import math
import os
import tempfile

VERSION = "optobench/1.0"
FAMILIES = ("ring", "mzi")
TASKS = ("predict", "diagnose", "design")
CELLS = tuple((d, t) for d in FAMILIES for t in TASKS)
VARIANTS = {
    ("ring", "predict"): ("through", "field"),
    ("ring", "diagnose"): ("branch", "mechanism"),
    ("ring", "design"): ("notch", "complex_target"),
    ("mzi", "predict"): ("ports", "field"),
    ("mzi", "diagnose"): ("phase", "imbalance"),
    ("mzi", "design"): ("routing", "complex_target"),
}
COUNTS = {"demo": 2, "dev": 32, "v1-test": 64}
TRACKS = ("direct", "tools")
MAX_TOOLS = 4
TOL = 0.02


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def dumps(obj):
    return json.dumps(obj, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def strict(text):
    def distinct(pairs):
        d = dict(pairs)
        require(len(pairs) == len(d), "duplicate key")
        return d

    def reject(tok):
        raise ValueError("nonfinite number")

    return json.loads(text, object_pairs_hook=distinct, parse_constant=reject)


def hash_bytes(data):
    return sha256(data).hexdigest()


def digest(obj):
    return hash_bytes(dumps(obj).encode())


def read(p):
    return strict(Path(p).read_text(encoding="utf-8"))


def lines(p):
    return [strict(line) for line in Path(p).read_text(encoding="utf-8").splitlines()]


def jsonl(rows):
    return "".join(dumps(x) + "\n" for x in rows)


def write(path, data, *, once=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data if isinstance(data, str) else dumps(data) + "\n")
            f.flush()
            os.fsync(f.fileno())
            f.close()
            if once:
                os.link(temp, path)
            else:
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def numbers(values, n):
    return (
        type(values) is list
        and len(values) == n
        and all(type(x) in (int, float) and abs(x) <= 1e6 and math.isfinite(x) for x in values)
    )


def operations(q):
    return {"predict": ["solve"], "diagnose": ["fit"], "design": ["fit", "check"]}[q["task"]]


def offer(q, track):
    require(track in TRACKS, "track")
    return {
        **q,
        "allowed_tools": operations(q) if track == "tools" else [],
        "budget": MAX_TOOLS if track == "tools" else 0,
    }
