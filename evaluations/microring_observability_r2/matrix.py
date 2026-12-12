"""R2 stage launcher, atomic group shards, seed and code commitments."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import resource
import secrets
import subprocess
import tempfile
import time
import traceback

from .experiment import group
from .simulation import checks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = HERE / "results"
STATE = ROOT / ".optobench-real-chips/r2"
SIZES = {"pilot": 80, "development": 2000, "sealed": 5000}
SEEDS = {"pilot": 51874294571, "development": 7683204543}
RUN_FILES = [
    "matrix.py",
    "experiment.py",
    "refit.py",
    "reader.py",
    "sampling.py",
    "simulation.py",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)


def save(path, obj):
    atomic(
        path,
        (
            json.dumps(
                obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
            )
            + "\n"
        ).encode(),
    )


def revision(names):
    return {name: sha((HERE / name).read_bytes()) for name in names}


def version():
    return sha(json.dumps(revision(RUN_FILES), sort_keys=True).encode())


def freeze():
    if not (PUBLIC / "development.csv.gz").exists():
        raise ValueError("complete development first")
    secret = STATE / "sealed.seed"
    secret.parent.mkdir(exist_ok=True, parents=True)
    if not secret.exists():
        with secret.open("xb") as f:
            f.write(secrets.token_bytes(32))
    names = RUN_FILES + [
        "analysis.py",
        "preregistration.md",
        "results/development.csv.gz",
    ]
    doc = dict(
        frozen=revision(names),
        counts=SIZES,
        explicit_seeds=SEEDS,
        seed_sha256=sha(secret.read_bytes()),
        engine=checks(),
    )
    path = HERE / "freeze.json"
    if path.exists() and doc != json.loads(path.read_bytes()):
        raise ValueError("a different freeze already exists")
    save(path, doc)
    print("freeze", sha(path.read_bytes()))


def verify(seed):
    lock = json.loads((HERE / "freeze.json").read_bytes())
    if sha(seed) != lock["seed_sha256"] or revision(lock["frozen"]) != lock["frozen"]:
        raise ValueError("commitment mismatch")
    # Require a checked-in protocol and manifest before generating any sealed result.
    path = HERE.relative_to(ROOT)
    for name in ["freeze.json", *lock["frozen"]]:
        expected = subprocess.check_output(
            ["git", "show", "HEAD:" + str(path / name)], cwd=ROOT
        )
        if expected != (HERE / name).read_bytes():
            raise ValueError("uncommitted changes to " + name)


def shard(task):
    key, start, stop, folder = task
    path = folder / f"{start:05d}.json.gz"
    if path.exists():
        raw = gzip.decompress(path.read_bytes())
        if sha(raw) != path.with_suffix(".sha").read_text():
            raise ValueError(f"bad shard {path}")
        return True, 0
    chunks = []
    for i in range(start, stop):
        try:
            chunks.append(group(key, i))
        except Exception:
            save(
                folder / f"{i:05d}-{time.time_ns()}.error",
                dict(group=i, error=traceback.format_exc()),
            )
            raise
    raw = json.dumps(chunks, allow_nan=False, separators=(",", ":")).encode()
    atomic(path.with_suffix(".sha"), sha(raw).encode())
    atomic(path, gzip.compress(raw, compresslevel=2, mtime=0))
    return False, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def publish(folder, count, path):
    def batches():
        for file in sorted(folder.glob("*.json.gz")):
            yield from json.loads(gzip.decompress(file.read_bytes()))

    fields = {}
    ids = set()
    for rows in batches():
        assert (
            len(rows) == 32
            and len({(row["method"], row["budget"]) for row in rows}) == 32
        )
        ids.add(rows[0]["group"])
        for row in rows:
            fields.update(dict.fromkeys(row))
    if len(ids) != count:
        raise ValueError("incomplete or duplicate group set")
    buffer = io.BytesIO()
    with gzip.GzipFile(
        fileobj=buffer, mode="wb", compresslevel=5, mtime=0
    ) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(fields), lineterminator="\n"
            )
            writer.writeheader()
            for rows in batches():
                writer.writerows(rows)
    final = buffer.getvalue()
    if path.exists() and path.read_bytes() != final:
        raise ValueError(f"refusing to overwrite different output at {path}")
    atomic(path, final)
    return sha(final)


def execute(stage, workers, state, out, seedfile=None, limit=None):
    if stage == "sealed":
        seed = (seedfile or STATE / "sealed.seed").read_bytes()
        verify(seed)
        key = int.from_bytes(seed, "big")
    else:
        key = SEEDS[stage]
    start = time.monotonic()
    count = SIZES[stage]
    folder = state / (stage + "-" + version()[:12] + "-" + sha(str(key).encode())[:10])
    folder.mkdir(parents=True, exist_ok=True)
    step = 5 if stage == "pilot" else 20
    tasks = [(key, i, min(count, i + step), folder) for i in range(0, count, step)]
    done = 0
    reused = 0
    peak = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = [pool.submit(shard, t) for t in tasks[:limit]]
        for job in as_completed(pending):
            cached, rss = job.result()
            done += 1
            reused += cached
            peak = max(peak, rss)
            if done % 10 == 0:
                print(f"{done}/{len(tasks)} shards", flush=True)
    if done < len(tasks):
        print("checkpoint only", done, flush=True)
        return
    checksum = publish(folder, count, out / f"{stage}.csv.gz")
    stats = dict(
        stage=stage,
        seconds=time.monotonic() - start,
        groups=count,
        reused_shards=reused,
        shards=done,
        max_worker_rss_native=peak,
        workers=workers,
        shard_bytes=sum(f.stat().st_size for f in folder.iterdir()),
        digest=checksum,
        version=version(),
    )
    save(folder / f"run-{time.time_ns()}.json", stats)
    print(json.dumps(stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=[*SIZES, "freeze"])
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--out", type=Path, default=PUBLIC)
    parser.add_argument("--seedfile", type=Path)
    parser.add_argument(
        "--limit", type=int, help="stop at a shard checkpoint without publishing"
    )
    args = parser.parse_args()
    if args.stage == "freeze":
        freeze()
    else:
        execute(
            args.stage, args.workers, args.state, args.out, args.seedfile, args.limit
        )
