"""Local R3 study I/O. Publication and private judge material live separately."""

from pathlib import Path
from hashlib import sha256
import gzip
import os
import tempfile
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATE = Path(os.getenv("OPTO_R3_STATE", ROOT / ".optobench-real-chips/r3")).resolve()
RESULTS = HERE / "results"
BASE = "525427abd7dc69621eb5675f1ae8f47223c8b020"
HIST = json.loads(
    (HERE.parent / "microring_evidence_controls/freeze.json").read_text()
)["ollama"]
DEV_SEED = 732403991007
PRIMARY = "M1-49"
BRIDGE = "M0-49"
PLANS = (PRIMARY, BRIDGE, "M3-25", "M4-49", "M1-97", "M7-1025")
KINDS = ("single", "split", "neighbor")


def compact(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(obj):
    return sha256(compact(obj).encode()).hexdigest()


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    Path(f.name).replace(p)


def save(p, obj):
    write(p, (compact(obj) + "\n").encode())


def report(p, obj):
    write(
        p,
        (
            json.dumps(
                obj, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True
            )
            + "\n"
        ).encode(),
    )


def archive(p, obj):
    write(p, gzip.compress(compact(obj).encode(), compresslevel=2, mtime=0))


def unpack(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def require(ok, message):
    if not ok:
        raise ValueError(message)
