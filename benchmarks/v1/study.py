"""Precommit the design, collect locally in frozen order, and replay without networking."""

import argparse
import os
from pathlib import Path
import platform
import subprocess
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from optobench.v1 import bank, model, runner, report
from optobench.v1.common import (
    TRACKS,
    VERSION,
    COUNTS,
    CELLS,
    VARIANTS,
    MAX_TOOLS,
    TOL,
    digest,
    hash_bytes,
    read,
    strict,
    write,
    require,
)
from .models import MODELS, inventory

HERE = Path("benchmarks/v1")
PRIVATE = Path(os.environ.get("OPTOBENCH_V1_STUDY", ".optobench-private/v1")).resolve()
OUTPUT = PRIVATE / "official"
FREEZE = HERE / "freeze.json"
LOCAL = ZoneInfo("Asia/Shanghai")


def now():
    return datetime.now(LOCAL).strftime("%Y-%m-%d %H:%M:%S")


def sources():
    public = Path("src/optobench")
    files = [
        *sorted(public.rglob("*.py")),
        public / "microring/config.json",
        public / "v1/binding.json",
        Path("pyproject.toml"),
        Path("docs/v1/protocol.md"),
        Path("docs/v1/preregistration.md"),
        *sorted(HERE.glob("*.py")),
        HERE / "splits.json",
        HERE / "test-index.json",
        HERE / "dev.jsonl",
        HERE / "demo.jsonl",
        Path("examples/v1_client.py"),
    ]
    return {str(p): hash_bytes(p.read_bytes()) for p in files}


def preflight():
    result = {}
    for group, keys in (("pilot", ["qwen"]), ("preflight", MODELS)):
        for key in keys:
            for track in TRACKS:
                loc = PRIVATE / group / key / track
                r = read(loc / "pilot.json")
                require(r["calls"] == len(list(loc.rglob("intent.json"))), "pilot ledger")
                require(r["valid"] > 0, "missing runnable pilot")
                r["receipt"] = read(loc / "complete.json")
                r["resident"] = read(loc / "resident.json")
                result["/".join([group, key, track])] = r
    return result


def seal():
    require(not FREEZE.exists(), "already frozen")
    require(not OUTPUT.exists(), "formal ledger already exists")
    candidates = {}
    samples = preflight()
    for key in MODELS:
        for track in TRACKS:
            loc = PRIVATE / "preflight" / key / track
            require(len(runner.score(loc)) == 12, "pilot replay")
    used = sum(v["calls"] for v in samples.values())
    n = COUNTS["v1-test"] * len(CELLS)
    planned = len(MODELS) * n * (2 + MAX_TOOLS)
    require(used + planned <= 8000, "request budget")
    for key, name in MODELS.items():
        data = inventory(key)
        require(data == read(PRIVATE / "preflight" / key / "model.json"), "model changed")
        for track in TRACKS:
            resident = samples[f"preflight/{key}/{track}"]["resident"]
            require(
                any(
                    m["digest"] == data["digest"] and m["context_length"] == model.OPTIONS["num_ctx"]
                    for m in resident
                ),
                "loading context",
            )
        candidates[key] = data
    require(
        len(set(m["digest"] for m in candidates.values())) == 3
        and len(set(m["family"] for m in candidates.values())) >= 2,
        "identity coverage",
    )
    if not (HERE / "splits.json").exists():
        bank.seal(HERE)
    manifest = read(HERE / "splits.json")
    runner.stable(Path("src/optobench/v1/binding.json"), manifest["splits"]["v1-test"])
    qs, _ = bank.load("v1-test")
    require(len(qs) == n, "test count")
    schedule = []
    for key in ("simple", "numerical", *MODELS):
        for track in TRACKS:
            pilot = samples.get(f"preflight/{key}/{track}")
            schedule.append(
                dict(
                    key=key,
                    track=track,
                    n=n,
                    expected_seconds=round(pilot["seconds"] * n / pilot["n"], 2) if pilot else 0,
                )
            )
    frozen = dict(
        version=VERSION,
        revision=bank.REV,
        scheduled=schedule,
        physical_groups=n,
        sessions=n * 2 * len(candidates),
        sources=sources(),
        models=candidates,
        pilot=samples,
        gen_preflight=used,
        gen_limit=8000,
        formal_ceiling=planned,
        teacher="none",
        options=model.OPTIONS,
        timeout=model.TIMEOUT,
        max_tools=MAX_TOOLS,
        tolerance=TOL,
        order=digest([q["id"] for q in qs]),
        host=dict(python=platform.python_version(), os=platform.platform(), arch=platform.machine()),
        weights="equal cells, two equal strata each, separate tracks",
    )
    write(FREEZE, frozen, once=True)
    print(
        now(), "冻结", used, planned, "预计秒", sum(s["expected_seconds"] for s in schedule), flush=True
    )


def check():
    plan = read(FREEZE)
    require(plan["sources"] == sources(), "frozen source changed")
    qs, keys = bank.load("v1-test")
    require(plan["order"] == digest([q["id"] for q in qs]), "order")
    require(sorted(digest(q) for q in qs) == read(HERE / "test-index.json"), "question commitment")
    for d, t in CELLS:
        for v in VARIANTS[d, t]:
            require(
                sum(q["device"] == d and q["task"] == t and q["variant"] == v for q in qs) == 32,
                "cell balance",
            )
    return plan


def check_bank():
    """Full split regeneration is only used by the curator during independent acceptance."""
    split = read(HERE / "splits.json")
    seed = (bank.root() / "seed").read_text()
    require(digest(seed) == split["seed_commitment"], "seed changed")
    seen = set()
    for suite, value in [*bank.PUBLIC_SEEDS.items(), ("v1-test", seed)]:
        questions, keys, groups = bank.generate(suite, value)
        require(not seen.intersection(groups), "group overlap")
        seen.update(groups)
        require(
            split["splits"][suite]
            == dict(
                groups=digest(sorted(groups)),
                inputs=digest(questions),
                binding=digest(keys),
                n=len(questions),
            ),
            "reproduction",
        )
    return split["seed_commitment"]


def status(line):
    print(now(), line, flush=True)
    p = Path("STATUS.md")
    stamp = "<!-- V1-NEXT -->"
    write(p, p.read_text().replace(stamp, f"- {now()}　{line}\n\n{stamp}"))


def config_for(plan, key):
    if key not in plan["models"]:
        return runner.participant(key)
    meta = plan["models"][key]
    return dict(
        adapter="ollama",
        name=meta["name"],
        digest=meta["digest"],
        thinking="thinking" in meta["capabilities"],
    )


def collect():
    plan = check()
    sha = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", str(FREEZE)], text=True
    ).strip()
    require(
        sha
        and subprocess.check_output(["git", "show", sha + ":" + str(FREEZE)]) == FREEZE.read_bytes(),
        "commit freeze before requests",
    )
    runner.stable(OUTPUT / "origin.json", dict(freeze=sha, plan=digest(plan)))

    def log_health(event, args):
        if (
            event == "urllib.Request"
            and args[0].startswith(model.HOST + "/api/")
            and not args[0].endswith("/chat")
        ):
            with (OUTPUT / "health.log").open("a") as f:
                print(now(), args[0].rsplit("/", 1)[-1], file=f)

    import sys

    sys.addaudithook(log_health)
    count = used = 0
    last = time.monotonic()
    last_count = 0
    issues = []
    for pos, stage in enumerate(plan["scheduled"]):
        key, track = stage["key"], stage["track"]
        cfg = config_for(plan, key)
        loc = OUTPUT / key / track
        if (loc / "complete.json").exists():
            rows = runner.score(loc)
            if not (loc / "runtime.json").exists():
                runner.stable(loc / "runtime.json", {"seconds": None})
            if key in MODELS:
                count += len(rows)
                used += sum(r["calls"] for r in rows)
            continue
        if key in MODELS:
            try:
                require(inventory(key) == plan["models"][key], "model identity")
            except (ValueError, KeyError, OSError) as exc:
                issues.append((key, track, str(exc)))
                print("模型检查失败", issues[-1], flush=True)
                continue
        start = time.monotonic()

        def progress(i, n, record):
            nonlocal count, used, last, last_count
            if key not in MODELS:
                return
            count += 1
            used += record["cost"]["calls"]
            require(used <= plan["formal_ceiling"], "stage budget")
            if i == 1 and not (loc / "loaded.json").exists():
                try:
                    seen = strict(model.transport(model.HOST + "/api/ps"))["models"]
                    write(
                        loc / "loaded.json",
                        [{k: m.get(k) for k in ("name", "digest", "context_length")} for m in seen],
                    )
                except (ValueError, OSError, KeyError) as exc:
                    print("驻留信息缺失", type(exc).__name__, flush=True)
            tick = time.monotonic()
            if i % 20 == 0 or i == 1 or i == n:
                print(now(), key, track, i, n, "累计会话", count, "请求", used, flush=True)
            if tick - last >= 600 or i == n:
                speed = (count - last_count) * 60 / max(tick - last, 0.001)
                later = plan["scheduled"][pos + 1 :]
                left = (n - i) * 60 / max(speed, 0.1) + sum(s["expected_seconds"] for s in later)
                queue = "、".join(s["key"] + "/" + s["track"] for s in later) or "独立复评"
                status(
                    f"{key}/{track} 完成 {i}/{n}，全矩阵 {count}/{plan['sessions']}（{100 * count / plan['sessions']:.1f}%）。正式生成 {used}，含开发 {used + plan['gen_preflight']}/8000。近期 {speed:.1f} 会话/分，估计余 {left / 60:.1f} 分钟。后续 {queue}。下一条命令为 python -m benchmarks.v1.study review。"
                )
                last, last_count = tick, count

        runner.run(loc, cfg, "v1-test", track, release=track == "tools", progress=progress)
        wall = round(time.monotonic() - start, 6)
        runner.stable(loc / "runtime.json", dict(seconds=wall))
        print(now(), "已完成", key, track, wall, flush=True)
    require(not issues, issues)
    require(count == plan["sessions"], "unfinished")


def review(out):
    plan = check()
    seed = check_bank()
    require(not out.exists() or not any(out.iterdir()), "use a new output directory")
    origin = read(OUTPUT / "origin.json")
    require(origin["plan"] == digest(plan), "frozen plan")
    rows = []
    stages = []
    ids = None
    calls = 0
    for stage in plan["scheduled"]:
        name, track = stage["key"], stage["track"]
        loc = OUTPUT / name / track
        m = read(loc / "run.json")
        require(
            m["participant"] == config_for(plan, name)
            and m["suite"] == "v1-test"
            and m["track"] == track
            and m["filters"] == {}
            and m["release"] == (track == "tools"),
            "configuration",
        )
        rr = runner.score(loc)
        ix = [r["id"] for r in rr]
        if ids is None:
            ids = ix
        require(ids == ix and len(set(ix)) == stage["n"] and digest(ix) == plan["order"], "not matched")
        n = sum(r["calls"] for r in rr)
        require(
            n == len(list(loc.rglob("intent.json"))) == len(list(loc.rglob("response.json"))),
            "transcript count",
        )
        calls += n
        stages.append(
            dict(
                key=name,
                track=track,
                n=len(rr),
                calls=n,
                receipt=read(loc / "complete.json"),
                seconds=read(loc / "runtime.json")["seconds"],
                scores=digest(rr),
                loaded=read(loc / "loaded.json") if (loc / "loaded.json").exists() else [],
            )
        )
        rows.extend(rr)
    require(calls <= plan["formal_ceiling"], "budget")
    require(read(PRIVATE / "showcase" / "run.json")["suite"] == "demo", "examples must be public demo")
    cases = report.examples(PRIVATE / "showcase")
    require(len(cases) == 6 and all(c["score"]["success"] for c in cases), "public example")
    # Test labels and solutions stay in the local judge. Release metrics keyed by anonymous IDs.
    units = report.publish(out, rows, cases, "OptoBench v1.0 · 六格能力报告")
    write(
        out / "scores.csv",
        report.csv_text([{k: v for k, v in r.items() if k != "evidence"} for r in rows]),
    )
    require(len(units) == len(stages) * 6 and all(u["n"] == 64 for u in units), "missing unit")
    totals = []
    differences = []
    for key in ("simple", "numerical", *plan["models"]):
        name = config_for(plan, key)["name"]
        for track in TRACKS:
            selected = [r for r in rows if r["participant"] == name and r["track"] == track]
            require(len(selected) == 384, "total samples")
            totals.append(dict(participant=name, track=track, **report.summarize(selected)))
        for device, task in (*CELLS, ("all", "all")):
            selected = [
                r
                for r in rows
                if r["participant"] == name
                and (device == "all" or (r["device"], r["task"]) == (device, task))
            ]
            a, b = ({r["id"]: r["success"] for r in selected if r["track"] == t} for t in TRACKS)
            require(a.keys() == b.keys(), "unmatched")
            both = sum(a[x] and b[x] for x in a)
            gain = sum(b.values()) - both
            loss = sum(a.values()) - both
            differences.append(
                dict(
                    participant=name,
                    device=device,
                    task=task,
                    n=len(a),
                    both=both,
                    tools_only=gain,
                    direct_only=loss,
                    neither=len(a) - both - gain - loss,
                    delta=(gain - loss) / len(a),
                )
            )
    write(out / "overall.csv", report.csv_text(totals))
    write(out / "paired.csv", report.csv_text(differences))
    from collections import Counter

    health = Counter(line.split()[-1] for line in (OUTPUT / "health.log").read_text().splitlines())
    rec = dict(
        health=dict(health),
        origin=origin,
        seed_commitment=seed,
        stages=stages,
        sessions=plan["sessions"],
        numeric_sessions=len(rows) - plan["sessions"],
        requests=calls,
        total_calls=plan["gen_preflight"] + calls,
        rows=digest(rows),
        artifacts={p.name: hash_bytes(p.read_bytes()) for p in sorted(out.iterdir())},
    )
    write(out / "verification.json", rec)
    print("复评", len(rows), "行", calls, "次正式请求", rec["rows"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("freeze", "collect", "review", "check"))
    p.add_argument("--out", type=Path, default=HERE / "results")
    args = p.parse_args()
    if args.command == "freeze":
        seal()
    elif args.command == "collect":
        with runner.exclusive(PRIVATE):
            collect()
    elif args.command == "check":
        check()
        check_bank()
        print("冻结清单与划分复核通过")
    else:
        review(args.out)
