"""Stage-locked local evaluation. A commit is mandatory before any test generation."""

from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import argparse
import platform
import time
import threading
import subprocess
from optobench.v1.common import digest, hash_bytes, require, lines, read, write
from optobench.v1.runner import stable, exclusive
from optobench.v11 import bank, runner, adapter, metrics
from optobench.v11.ledger import Journal, home, CAPS, TOTAL
from optobench.v11.core import LIMITS, TIME, TOL, VERSION
from .pilot import metadata, resident, HERE
from .history import audit as history

FREEZE = HERE / "freeze.json"
ROLES = ("B0", "B1", "G")


def now(ts=None):
    return datetime.fromtimestamp(ts if ts else time.time(), ZoneInfo("Asia/Shanghai")).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def log(text):
    stamp = "<!-- V11-NEXT -->"
    p = Path("STATUS.md")
    line = now() + " " + text
    print(line, flush=True)
    require(stamp in p.read_text(), "status marker")
    write(p, p.read_text().replace(stamp, f"- {line}\n\n{stamp}"))


def sources():
    files = [
        *Path("src/optobench").rglob("*.py"),
        *Path("src/optobench").rglob("*.json"),
        *HERE.glob("*.py"),
        *(
            HERE / k
            for k in (
                "dev.jsonl",
                "demo.jsonl",
                "test-index.json",
                "recovery.json",
                "development.json",
                "splits.json",
            )
        ),
        Path("pyproject.toml"),
        Path("examples/v11_client.py"),
        *(
            Path("docs/v1.1") / k
            for k in ("spec.md", "examples.md", "protocol.md", "preregistration.md")
        ),
    ]
    return {str(p): hash_bytes(p.read_bytes()) for p in sorted(files)}


def development():
    require(not FREEZE.exists(), "already frozen")
    stats = bank.construct(HERE)
    report = dict(
        splits=stats,
        controls=metrics.controls(*bank.load("dev")),
        v10_history=history(),
        pilot={},
        baselines={},
        seconds={},
    )
    for suite in ("demo", "dev"):
        results = []
        for name in ROLES:
            folder = home() / suite / name
            runner.run(folder, suite, "tools", name, dict(kind=name), phase="pilot")
            rows = runner.replay(folder)
            if name != "B0":
                require(all(r["success"] for r in rows), "reference failed")
            results.extend(rows)
        report["baselines"][suite] = metrics.table(results, ["participant", "device", "task"])
    for name in adapter.MODELS:
        for track in ("tools", "direct"):
            secs = 0
            ids = set()
            for stage in ("pilots", "confirm"):
                folder = home() / stage / name / track
                info = read(folder / "pilot.json")
                report["pilot"][f"{stage}/{name}/{track}"] = info
                for q in lines(folder / "questions.jsonl"):
                    if (q["task"] == "predict") == (stage == "confirm"):
                        r = read(folder / "sessions" / q["id"] / "first.json")
                        secs += r["cost"]["seconds"]
                        ids.add(q["id"])
            require(len(ids) == 24, "pilot selection")
            report["seconds"][f"{name}/{track}"] = round(secs * (16 if track == "tools" else 2), 3)
    db = Journal(readonly=True)
    require(
        sum(v["calls"] for v in report["pilot"].values()) == db.counts()["pilot"] <= CAPS["pilot"],
        "preflight accounting",
    )
    report.update(pilot_count=db.counts()["pilot"], pilot_journal=digest(db.rows("pilot")))
    db.close()
    stable(HERE / "development.json", report)
    print("开发", stats["dev"]["n"], report["pilot_count"], report["seconds"])


def schedule(dev):
    items = []
    for name in (*ROLES, *adapter.MODELS):
        for track in ("tools",) if name in ROLES else ("tools", "direct"):
            f = {} if track == "tools" else {"subset": True}
            qs, _ = runner.select("test", track, f)
            n = 384 if track == "tools" else 48
            require(len(qs) == n, "roster")
            items.append(
                dict(
                    name=name,
                    track=track,
                    n=n,
                    filters=f,
                    order=digest([q["id"] for q in qs]),
                    expected=dev["seconds"].get(f"{name}/{track}", 0),
                )
            )
    return items


def budget(j):
    counts = j.counts()
    require(
        counts.get("pilot", 0) <= CAPS["pilot"] and counts.get("check", 0) <= CAPS["check"],
        "stage caps",
    )
    require(
        sum(counts.values())
        + CAPS["official"]
        - counts.get("official", 0)
        + CAPS["check"]
        - counts.get("check", 0)
        <= TOTAL,
        "total cap",
    )
    return counts


def freeze():
    require(not FREEZE.exists() and not (home() / "official").exists(), "frozen or started")
    dev = read(HERE / "development.json")
    j = Journal(readonly=True)
    used = budget(j)
    require(
        used == dict(pilot=dev["pilot_count"]) and digest(j.rows("pilot")) == dev["pilot_journal"],
        "pilot changed",
    )
    j.close()
    configs = {key: metadata(key) for key in adapter.MODELS}
    for name, c in configs.items():
        for folder in ("pilots", "confirm"):
            require(c == read(home() / folder / name / "config.json"), "different models")
    require(len({m["digest"] for m in configs.values()}) == 3, "identity")
    stats = bank.construct(HERE, seal=True)
    qs, keys = bank.load("test")
    require(len(qs) == 384 and stats["test"]["mothers"] == 320, "group total")
    for q in qs:
        offer = runner.packet(q, "tools")
        answer = runner.engine.session(offer, "quality", dict(kind="B1"))
        require(runner.engine.score(q, keys[q["id"]], answer)["success"] == 1, "solver QA")
    plan = dict(
        protocol=VERSION,
        sources=sources(),
        models=configs,
        stages=schedule(dev),
        quality=stats,
        caps=CAPS,
        total=TOTAL,
        used=used,
        timeouts=TIME,
        limits=LIMITS,
        tolerance=TOL,
        bootstrap=dict(n=metrics.BOOT, seed=metrics.SEED),
        matched=48,
        machine=dict(system=platform.platform(), python=platform.python_version()),
        prior_pilot_commit="85315f2a37a94a2ffc86fe411d07c341df6116eb",
    )
    write(FREEZE, plan, once=True)
    print("冻结", stats["test"], "最坏累计", sum(used.values()) + CAPS["official"] + CAPS["check"])


def check():
    plan = read(FREEZE)
    require(sources() == plan["sources"], "frozen source changed")
    require(plan["quality"] == bank.construct(HERE, True, True), "split mismatch")
    qs, _ = bank.load("test")
    require(sorted(digest(q) for q in qs) == read(HERE / "test-index.json"), "test commitments")
    require(schedule(read(HERE / "development.json")) == plan["stages"], "schedule binding")
    return plan


def expected(stage, plan):
    name = stage["name"]
    track = stage["track"]
    return dict(
        suite="test",
        name=name,
        track=track,
        filters=stage["filters"],
        phase="official",
        config=plan["models"].get(name, dict(kind=name)),
        release=track == "direct",
        namespace=f"official/{name}/{track}",
    )


def collect():
    plan = check()
    path = home() / "official"
    sha = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", str(FREEZE)], text=True
    ).strip()
    require(
        sha
        and subprocess.check_output(["git", "show", sha + ":" + str(FREEZE)])
        == FREEZE.read_bytes(),
        "commit freeze first",
    )
    db = Journal()
    used = budget(db)
    require(
        used["pilot"] == plan["used"]["pilot"]
        and digest(db.rows("pilot")) == read(HERE / "development.json")["pilot_journal"],
        "pilot binding",
    )
    stable(path / "origin.json", dict(freeze=sha, plan=digest(plan)))
    stages = plan["stages"]
    failed = []
    initial = sum(1 for k in adapter.MODELS for x in (path / k).glob("*/sessions/*/first.json"))
    state = dict(n=initial, t=time.monotonic(), before=initial, index=3, done=0, issue="无")
    stop = threading.Event()
    lock = threading.Lock()

    def tick():
        with lock:
            s = stages[state["index"]]
            count = state["n"]
            stamp = time.monotonic()
            speed = (count - state["before"]) * 60 / max(stamp - state["t"], 0.01)
            state.update(t=stamp, before=count)
            recent = Journal(readonly=True)
            requests = recent.rows("official")
            counts = recent.counts()
            recent.close()
            last = max((r[3] for r in requests if r[3]), default=None)
            later = stages[state["index"] + 1 :]
            queue = "、".join(f"{v['name']}/{v['track']}" for v in later) or "独立复评"
            eta = sum(v["expected"] for v in later) + (s["n"] - state["done"]) * 60 / max(
                speed, 0.1
            )
            log(
                f"{s['name']}/{s['track']} 已完成 {state['done']}/{s['n']}，累计 {count}/1296（{100 * count / 1296:.1f}%），正式已预占 {len(requests)} 次，累计 {sum(counts.values())}/8000。最近回复落盘 {now(last) if last else '无'}，近期 {speed:.1f} 题/分。估计余 {eta / 60:.1f} 分，后续 {queue}。阻塞 {state['issue']}。下一条命令为 python -m benchmarks.v11.review。"
            )

    def watch():
        while not stop.wait(260):
            tick()

    monitor = threading.Thread(target=watch, daemon=True)
    monitor.start()
    try:
        done = 0
        for pos, stage in enumerate(stages):
            name = stage["name"]
            track = stage["track"]
            loc = path / name / track
            model = name in adapter.MODELS
            cfg = expected(stage, plan)
            if (loc / "complete.json").is_file():
                runner.replay(loc, expected=cfg)
                if model:
                    done += stage["n"]
                continue
            if model:
                state.update(index=pos, done=0)
                try:
                    require(metadata(name) == cfg["config"], "identity")
                except (OSError, KeyError, ValueError) as exc:
                    state["issue"] = str(exc)
                    failed.append([name, track, str(exc)])
                    log(f"{name}/{track} 身份检查失败，保留排程 {stage['n']} 个未运行。{exc}")
                    continue
            started = time.monotonic()
            print(now(), "start", name, track, flush=True)

            def progress(i, n, rec):
                if not model:
                    return
                if i == 1:
                    try:
                        require(resident(loc, cfg["config"]), "resident digest")
                    except (OSError, KeyError, ValueError) as exc:
                        state["issue"] = str(exc)
                state.update(n=max(initial, done + i), done=i)
                if i == 1 or i % 16 == 0 or i == n:
                    print(
                        now(),
                        name,
                        track,
                        i,
                        n,
                        "累计",
                        state["n"],
                        "生成",
                        db.counts(),
                        flush=True,
                    )

            runner.run(loc, **cfg, db=db, callback=progress)
            stable(loc / "elapsed.json", dict(seconds=round(time.monotonic() - started, 6)))
            if model:
                done += stage["n"]
                tick()
        require(not failed and done == 1296, failed)
    finally:
        stop.set()
        monitor.join()
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["development", "freeze", "check", "collect"])
    with exclusive(home()):
        {"development": development, "freeze": freeze, "check": check, "collect": collect}[
            p.parse_args().stage
        ]()
