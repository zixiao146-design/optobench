"""Paired, resumable numerical study. All fits are functions solely of the visible observation."""

import argparse
import csv
import gzip
import io
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import baselines, judge, physics
from .common import (
    STATE,
    HERE,
    RESULTS,
    DEV_SEED,
    PLANS,
    PRIMARY,
    BRIDGE,
    archive,
    unpack,
    digest,
    require,
    report,
    sha,
    write,
)
from .scoring import row_base, scored

N = {"development": 2000, "sealed": 5000, "check": 40}
OOD = ("parameter", "instrument", "external", "equivalent")
SIZES = {k: 120 for k in OOD}
COMPUTE = (
    "common.py",
    "matrix.py",
    "scoring.py",
    "baselines.py",
    "fitting.py",
    "physics.py",
    "judge.py",
)


def version():
    return digest([sha(HERE / k) for k in COMPUTE])


def cohort(stage):
    return [(stage, i) for i in range(N[stage])] + (
        [(d, i) for d, n in SIZES.items() for i in range(n)]
        if stage == "sealed"
        else []
    )


def key(stage):
    if stage == "sealed":
        from .lock import verify

        return verify()
    return DEV_SEED if stage == "development" else 7791831


def location(state, stage, seed):
    return (
        state / "matrix" / (stage + "-" + version()[:12] + "-" + digest(str(seed))[:12])
    )


def group_path(folder, panel, i):
    return folder / panel / f"{i:05}.gz"


def capture(frame, scheme):
    obs = physics.observe(frame, scheme)
    cost = physics.cost(frame, scheme)
    require(
        len(set(obs["x"])) == len(obs["y"]) == cost["diagnostic"],
        "non-distinct coordinates",
    )
    monitor = None
    if scheme == BRIDGE:
        # Separate historical acquisition cost audit. Never given to a reader or used to normalize.
        pool = physics.permitted(physics.X)
        wings = physics.evenly(pool[abs(physics.X[pool]) >= 0.255], 16)
        monitor = dict(x=physics.X[wings].tolist(), y=frame.observed[wings].tolist())
        require(len(set(obs["x"] + monitor["x"])) == cost["unique"], "monitor cost")
    original = digest(obs)
    start = time.monotonic()
    pack = baselines.evaluate(obs)
    fit_time = time.monotonic() - start
    require(digest(obs) == original, "fitter changed public inputs")
    gold = judge.assess(frame, obs)
    require(digest(obs) == original, "judge changed public inputs")
    return dict(obs=obs, pack=pack, cost=cost, gold=gold, monitor=monitor), fit_time


def prepare(seed, panel, i):
    f = physics.generate(seed, i, ood=panel if panel in OOD else None)
    bundles = {}
    times = {}
    for scheme in PLANS if panel not in OOD else (PRIMARY,):
        bundles[scheme], times[scheme] = capture(f, scheme)
    if panel == "sealed" and i < 80:
        for variant, kw in (
            ("noise", dict(noise_scale=1.1)),
            ("rescan", dict(repeat=1)),
        ):
            other = physics.generate(seed, i, **kw)
            require(other.metadata["group"] == f.metadata["group"], "resample identity")
            bundles[variant], times[variant] = capture(other, PRIMARY)
    for b in bundles.values():
        require(
            b["gold"]["power"] == bundles[PRIMARY]["gold"]["power"], "test scan drift"
        )
    return dict(meta=f.metadata, observations=bundles), times


def checked(path):
    obj = unpack(path)
    require(digest(obj) == path.with_suffix(".sha").read_text(), str(path))
    return obj


def compute(task):
    panel, i, seed, folder, recompute = task
    path = group_path(folder, panel, i)
    try:
        if path.exists():
            old = checked(path)
            if recompute:
                raw, _ = prepare(seed, panel, i)
                require(
                    digest(raw) == digest(old["data"]),
                    "physical replay changed " + str(path),
                )
            return True
        require(not recompute, "missing frozen shard")
        raw, times = prepare(seed, panel, i)
        record = dict(data=raw, times=times)
        write(path.with_suffix(".sha"), digest(record).encode())
        archive(path, record)
        return False
    except Exception:
        report(
            folder / f"{panel}-{i:05}-{time.time_ns()}.error",
            dict(index=i, panel=panel, detail=traceback.format_exc()),
        )
        raise


def base_for(data, panel, scheme):
    m = data["meta"]
    rec = dict(group=m["group"], panel=panel, plan=scheme, stratum=m["stratum"])
    b = data["observations"][scheme]
    return row_base(rec, b["obs"], b["gold"], b["cost"], b["pack"])


def rows(folder, stage):
    ids = set()
    for panel, i in cohort(stage):
        record = checked(group_path(folder, panel, i))
        data = record["data"]
        uid = data["meta"]["group"]
        require(uid not in ids, "duplicate id")
        ids.add(uid)
        for scheme, b in data["observations"].items():
            base = base_for(data, panel, scheme)
            pack = b["pack"]
            arms = dict(pack["arms"])
            if scheme == "M7-1025":
                arms["B7"] = arms["B6"]
            for arm, answer in arms.items():
                yield scored(base, b["obs"], pack, b["gold"], arm, answer)


def output(path, items):
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        with gzip.GzipFile(
            fileobj=tmp, filename="", mode="wb", mtime=0, compresslevel=4
        ) as stream:
            with io.TextIOWrapper(stream, encoding="utf-8", newline="") as f:
                writer = None
                for n, item in enumerate(items, 1):
                    if writer is None:
                        writer = csv.DictWriter(
                            f, fieldnames=list(item), lineterminator="\n"
                        )
                        writer.writeheader()
                    writer.writerow(item)
        temp = Path(tmp.name)
    if path.exists():
        require(sha(path) == sha(temp), "refusing to overwrite " + str(path))
        temp.unlink()
    else:
        temp.replace(path)
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=list(N))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--state", type=Path, default=STATE)
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--recompute", action="store_true")
    args = parser.parse_args()
    if args.stage == "check" and args.out == RESULTS:
        args.out = STATE / "smoke"
    seed = key(args.stage)
    start = time.monotonic()
    folder = location(args.state, args.stage, seed)
    tasks = [
        (panel, i, seed, folder, args.recompute) for panel, i in cohort(args.stage)
    ]
    cached = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for num, val in enumerate(
            pool.map(compute, tasks[: args.limit], chunksize=2), 1
        ):
            cached += int(val)
            if num % 100 == 0:
                print(num, len(tasks), round(time.monotonic() - start, 1), flush=True)
    if num != len(tasks):
        print("checkpoint", num)
        return
    path = args.out / (args.stage + "-numeric.csv.gz")
    count = output(path, rows(folder, args.stage))
    print(
        dict(
            stage=args.stage,
            groups=num,
            rows=count,
            seconds=round(time.monotonic() - start, 2),
            reused=cached,
            sha256=sha(path),
            version=version(),
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
