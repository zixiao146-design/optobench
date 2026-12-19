"""Reconstruct all scored rows from the sealed original directory without running participants."""

from collections import Counter, defaultdict
import os
from html import escape
from optobench.v1.common import require, read, write, digest, strict, lines, hash_bytes, jsonl
from optobench.v1.report import csv_text
from optobench.v11 import runner, report, bank, metrics
from optobench.v11.ledger import Journal, home, CAPS, TOTAL
from ..study import check, expected, HERE
from .archive import locate, verify

FREEZE = "561c2056873157456b76f397e7494386c447ce0d"
PLAN = "6a3c2a9d306f9e8da58d2496e14d083cf102fac2e48b1404e98018bac2371149"


def artifacts(folder):
    return {
        p.name: hash_bytes(p.read_bytes())
        for p in sorted(folder.iterdir())
        if p.is_file() and p.name != "verification.json"
    }


def budget_receipt(db, dev):
    manifest = read(home() / "archive.json")
    counts = db.counts()
    require(counts == manifest["counts"] and counts["pilot"] == dev["pilot_count"], "counts")
    require(sum(counts.values()) <= TOTAL and all(n <= CAPS[k] for k, n in counts.items()), "quota")
    require(digest(db.rows("pilot")) == dev["pilot_journal"], "preflight changed")
    require(
        all(digest(db.rows(k)) == manifest["phase"][k] for k in counts), "archive phase mismatch"
    )
    states = defaultdict(Counter)
    times = defaultdict(list)
    resources = defaultdict(Counter)
    for key, phase, ts, raw, h in db.db.execute(
        "SELECT key,phase,sent,payload,binding FROM intents ORDER BY rowid"
    ):
        envelope = strict(raw)
        result, left, _ = db.exchange(phase, key, envelope)
        require(left == h, "journal")
        times[phase].append(ts)
        states[phase][result["status"]] += 1
        r = resources[phase]
        r["wall_us"] += round(result["seconds"] * 1e6)
        if result["status"] == "received":
            try:
                body = strict(result["raw"])
                timings = {
                    field: body[field]
                    for field in (
                        "load_duration",
                        "prompt_eval_duration",
                        "eval_duration",
                        "total_duration",
                        "prompt_eval_count",
                        "eval_count",
                    )
                }
                if not all(type(v) is int and v >= 0 for v in timings.values()):
                    raise ValueError("backend fields")
            except (KeyError, TypeError, ValueError, RecursionError):
                r["missing_timings"] += 1
            else:
                r.update(timings)
                r["with_timings"] += 1
                r["max_prompt"] = max(r["max_prompt"], timings["prompt_eval_count"])
                r["max_output"] = max(r["max_output"], timings["eval_count"])
                r["reason_" + str(body.get("done_reason"))] += 1
    require(
        max(times["pilot"]) < min(times["official"]) < max(times["official"]) < min(times["check"]),
        "phase overlap",
    )
    return dict(
        counts=counts,
        timings={k: dict(c) for k, c in resources.items()},
        states={k: dict(c) for k, c in states.items()},
        phase=manifest["phase"],
        total=sum(counts.values()),
    )


def details(folder, rows):
    """Check full first-step traces. Only aggregate counts leave the private area."""
    c = Counter()
    for q, r in zip(lines(folder / "questions.jsonl"), rows, strict=True):
        z = read(folder / "sessions" / q["id"] / "first.json")
        require(digest(q) == z["input"] and q["id"] == r["id"], "question identity")
        require(
            r["calls"] <= q["actions"] + 1
            and r["actions"] <= q["actions"]
            and r["evaluations"] <= 60
            and r["analytic"] <= 4
            and r["iterations"] == 0,
            "budget",
        )
        require(r["actions"] == r["legal"] + r["errors"], "accounting")
        c["no_action"] += int(r["actions"] == 0)
        c["no_legal_tool"] += int(r["legal"] == 0)
        c["zero_call_failure"] += int(not r["actions"] and not r["success"])
        c["after_feedback"] += int(bool(r["errors"]) and r["valid"])
        c["recovered"] += int(bool(r["errors"]) and r["success"])
        c["attempts_with_error"] += int(r["errors"] > 0)
        c["deviation_failed"] += int(r["config_error"] and not r["success"])
        c["offered_invalid_final"] += int(r["offered"] and not r["valid"])
        c["invalid_final"] += int(not r["valid"])
        c["grounds_for_overclaim"] += int(r["level"] in ("insufficient", "equivalent"))
        for step in z["steps"]:
            msg = step.get("response", {})
            if "error" in msg:
                c["feedback:" + msg["error"]] += 1
            elif "status" in msg:
                c["returned:" + msg["status"]] += 1
    return dict(c)


def review_stage(stage, plan, db, private):
    root = home() / "official"
    folder = root / stage["name"] / stage["track"]
    meta = expected(stage, plan)
    rows = runner.replay(folder, db, meta)
    ids = [r["id"] for r in rows]
    require(
        len(ids) == len(set(ids)) == stage["n"] and digest(ids) == stage["order"], "stage identity"
    )
    elapsed = (
        read(folder / "elapsed.json")["seconds"] if (folder / "elapsed.json").exists() else None
    )
    loaded = []
    if stage["name"] in plan["models"]:
        loaded = read(folder / "loaded.json")
        require(
            any(
                k["digest"] == meta["config"]["digest"]
                and k["context_length"] == meta["config"]["options"]["num_ctx"]
                for k in loaded
            ),
            "wrong model",
        )
    if private:
        dest = private / stage["name"] / stage["track"]
        write(dest / "scores.jsonl", jsonl(rows))
        write(
            dest / "index.html",
            report.html(
                metrics.table(rows, ["track", "participant", "device", "task"]),
                metrics.table(rows, ["track", "participant"]),
                report.capture(folder, rows),
                f"{stage['name']} · {stage['track']}",
                private=True,
            ),
        )
    return rows, dict(
        name=stage["name"],
        track=stage["track"],
        n=len(rows),
        order=digest(ids),
        elapsed=elapsed,
        loaded=loaded,
        first=read(folder / "complete.json"),
        rows=digest(rows),
        counts=details(folder, rows),
    )


def paths(rows):
    """Observable execution stages. Failure groups are descriptive and mutually exclusive."""
    cells = defaultdict(Counter)
    for r in rows:
        if r["track"] != "tools" or r["participant"] == "G":
            continue
        counts = cells[r["participant"], r["device"], r["task"]]
        if r["success"]:
            event = "passed"
        elif not r["actions"]:
            event = "no_action"
        elif not r["legal"]:
            event = "no_legal"
        elif not r["offered"]:
            event = "no_passing_proposal"
        elif not r["valid"]:
            event = "offered_invalid"
        else:
            require(r["interpretation"] == 1, "inconsistent interpretation marker")
            event = "offered_wrong"
        counts[event] += 1
    return [
        dict(
            participant=n,
            device=d,
            task=t,
            n=sum(counts.values()),
            **{
                k: counts[k]
                for k in (
                    "passed",
                    "no_action",
                    "no_legal",
                    "no_passing_proposal",
                    "offered_invalid",
                    "offered_wrong",
                )
            },
        )
        for (n, d, t), counts in sorted(cells.items())
    ]


def publish(out, private=None):
    root = locate()
    require(not out.exists() or not any(out.iterdir()), "复评输出需使用空目录")
    if private:
        require(not private.exists() or not any(private.iterdir()), "裁判报告输出目录已存在")
    os.environ["OPTOBENCH_V11_HOME"] = str(root)
    archive_hash = verify(root)
    plan = check()
    origin = read(root / "official/origin.json")
    require(origin == dict(freeze=FREEZE, plan=PLAN) and digest(plan) == PLAN, "precommit")
    dev = read(HERE / "development.json")
    db = Journal(readonly=True)
    try:
        budget = budget_receipt(db, dev)
        post = runner.replay(root / "checks/cli", db, {"suite": "dev", "phase": "check"})
        require(len(post) == 1 and post[0]["calls"] == budget["counts"]["check"], "postflight")
        rows = []
        stages = []
        for stage in plan["stages"]:
            result, proof = review_stage(stage, plan, db, private)
            rows.extend(result)
            stages.append(proof)
    finally:
        db.close()
    require(
        len(rows) == 2448 and sum(r["calls"] for r in rows) == budget["counts"]["official"],
        "formal requests",
    )
    demo = root / "demo/B1"
    demo_rows = runner.replay(demo)
    require(len(demo_rows) == 24 and all(r["success"] for r in demo_rows), "demo")
    cases = report.capture(demo, demo_rows, public=True)
    qs, keys = bank.load("test")
    require(not {q["id"] for q in qs} & {r["id"] for r in demo_rows}, "example leakage")
    totals = metrics.table(rows, ["track", "participant"])
    cells = metrics.table(rows, ["track", "participant", "device", "task"])
    variants = metrics.table(rows, ["track", "participant", "device", "task", "variant"])
    levels = metrics.table(
        [r for r in rows if r["task"] == "diagnose"], ["track", "participant", "device", "level"]
    )
    pairs = metrics.paired(rows, keys)
    control = metrics.controls(qs, keys)
    data = dict(
        cells=cells,
        overall=totals,
        variants=variants,
        diagnosis=levels,
        paired=pairs,
        blind=control,
        paths=paths(rows),
    )
    for name, subset in (("intervals", False), ("matched-intervals", True)):
        dist = metrics.histogram(rows, keys, subset)
        write(out / (name + "-hist.json"), dist)
        data[name] = metrics.cluster(dist, subset)
    for k, v in data.items():
        write(out / (k + ".csv"), csv_text(v))
    write(out / "summary.json", data)
    write(out / "examples.json", cases)
    write(out / "index.html", report.html(cells, totals, cases, "可靠使用光学求解器", pairs))
    if private:
        write(private / "scores.csv", csv_text(rows))
        write(
            private / "index.html",
            '<meta charset="utf-8"><h1>裁判专用，禁止外发</h1>'
            + "".join(
                f'<p><a href="{s["name"]}/{s["track"]}/index.html">{escape(s["name"])} · {s["track"]} · {s["n"]}</a></p>'
                for s in stages
            ),
        )
    proof = dict(
        origin=origin,
        groups=plan["quality"]["test"]["mothers"],
        questions=len(qs),
        stages=stages,
        scored=len(rows),
        models=sum(s["n"] for s in stages if s["name"] in plan["models"]),
        score_digest=digest(rows),
        archive=archive_hash,
        archive_files=len(read(root / "archive.json")["files"]),
        budget=budget,
        postflight=dict(
            n=1, success=post[0]["success"], calls=post[0]["calls"], scores=digest(post)
        ),
        files=artifacts(out),
    )
    write(out / "verification.json", proof)
    print("从只读原档完成复评", len(rows), digest(rows), budget["counts"])
    return proof
