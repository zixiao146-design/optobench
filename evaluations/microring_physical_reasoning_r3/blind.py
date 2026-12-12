"""Ollama participant runner, adjudication and deterministic replay of previously saved responses."""

import argparse
import fcntl
import gzip
import io
from pathlib import Path
import signal
import time

from . import ledger, trial
from .common import (
    RESULTS,
    STATE,
    PRIMARY,
    compact,
    digest,
    require,
    report,
    read,
    save,
    write,
    sha,
)
from .matrix import checked, base_for, group_path, location, output, key as seed_for
from .scoring import joint, scored
from .schedule import roster, key as jobname
from .lock import config


def packet(root, rec):
    panel, i, plan, arm, variant, order = rec
    data = checked(group_path(root, panel, i))["data"]
    name = variant if variant in ("noise", "rescan") else plan
    return data, name, data["observations"][name]


def job(rec, root, review):
    panel, i, plan, arm, variant, order = rec
    data, name, b = packet(root, rec)
    folder = STATE / "wire" / jobname(rec)
    responses = trial.run(folder, b["obs"], b["pack"], arm, variant, order, review)
    done = dict(
        task=jobname(rec),
        group=data["meta"]["group"],
        input_hash=digest(b["obs"]),
        wire_files={
            p.relative_to(folder).as_posix(): sha(p)
            for p in sorted(folder.rglob("*.json"))
            if p.name != "completed.json"
        },
        results_sha256=digest(responses),
    )
    path = folder / "completed.json"
    if review or path.exists():
        require(done == read(path), "wire ledger changed " + str(path))
    else:
        save(path, done)
    return responses, data, name, b, done


def run(limit=None):
    seed = seed_for("sealed")
    root = location(STATE, "sealed", seed)
    plan = config()
    tasks = list(roster(plan["main"]))
    ledger.identify()
    start = time.monotonic()
    new = 0
    requests = 0
    invalid = 0
    consecutive = 0
    existing = 0
    stopping = False

    def stop(sig, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    folder = STATE / "wire"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for n, rec in enumerate(tasks, 1):
            dest = folder / jobname(rec) / "completed.json"
            if dest.exists():
                existing += 1
                continue
            if new % 50 == 0:
                ledger.identify()
            if stopping:
                break
            results, *_ = job(rec, root, False)
            end = results[rec[3]]
            new += 1
            requests += end["calls"]
            invalid += int(end["error"] is not None)
            consecutive = (
                consecutive + 1 if end["error"] and not end["prompt_tokens"] else 0
            )
            if consecutive >= 3:
                raise RuntimeError(
                    "Three unavailable responses. Check local service before resuming."
                )
            if n % 20 == 0 or new == 1 or stopping or n == len(tasks):
                info = dict(
                    timestamp=time.time(),
                    done=n,
                    jobs=len(tasks),
                    existing=existing,
                    session_calls=requests,
                    seconds=round(time.monotonic() - start, 2),
                    invalid=invalid,
                )
                save(folder / "progress.json", info)
                print(compact(info), flush=True)
            if stopping or new == limit:
                break
    if stopping:
        raise SystemExit(130)


def adjudicate(out):
    seed = seed_for("sealed")
    root = location(STATE, "sealed", seed)
    plan = config()
    tasks = list(roster(plan["main"]))
    wire = io.BytesIO()
    index = []
    total = 0

    def results():
        nonlocal total
        with gzip.GzipFile(fileobj=wire, mode="wb", compresslevel=4, mtime=0) as stream:
            for rec in tasks:
                panel, i, scheme, arm, variant, order = rec
                answers, data, name, b, done = job(rec, root, True)
                base = base_for(data, panel, name)
                base.update(plan=scheme, variant=variant, order=order)
                index.append(digest(done))
                last = answers[arm]
                total += last["calls"]
                shown = dict(
                    group=base["group"],
                    panel=panel,
                    plan=scheme,
                    variant=variant,
                    order=order,
                    input_hash=done["input_hash"],
                    arm=arm,
                    replies=answers,
                )
                stream.write((compact(shown) + "\n").encode())

                def mark(label, ans, info):
                    return scored(
                        base, b["obs"], b["pack"], b["gold"], label, ans, info
                    )

                for label, result in answers.items():
                    yield mark(label, result["decision"], result)
                if not variant and arm != "Qold" and scheme == PRIMARY:
                    mix = joint(last["decision"], b["pack"]["arms"]["B6"])
                    yield mark("J-" + arm[2:], mix, last)

    count = output(out / "models.csv.gz", results())
    logs = out / "responses.jsonl.gz"
    if logs.exists():
        require(logs.read_bytes() == wire.getvalue(), "changed responses")
    else:
        write(logs, wire.getvalue())
    summary = dict(
        jobs=len(index),
        ledger=digest(index),
        requests=total,
        rows=count,
        scored_sha256=sha(out / "models.csv.gz"),
        replies_sha256=sha(logs),
    )
    report(out / "ledger.json", summary)
    print(compact(summary))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["run", "score"])
    p.add_argument("--out", type=Path, default=RESULTS)
    p.add_argument("--limit", type=int)
    args = p.parse_args()
    if args.command == "run":
        run(args.limit)
    else:
        adjudicate(args.out)
