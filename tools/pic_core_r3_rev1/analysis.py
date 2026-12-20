"""从归档分片按字段独立重算判定、保护前后结果与费用。不调用实验包。"""

import csv
import gzip
import json
import sys
import hashlib
from collections import Counter
from pathlib import Path

A = Path("artifacts/pic_core_r3_rev1")


def read(p):
    with gzip.open(p, "rt") if p.suffix == ".gz" else p.open() as f:
        return json.load(f)


def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def lines(p):
    return [json.loads(line) for line in p.read_text().splitlines()]


def table(p, data):
    with p.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def passes(test):
    return (
        all(all(test[g]["tests"].values()) for g in ("coarse", "fine"))
        and test["difference"] < 0.004
    )


def recount(rec):
    b = rec["client"]
    s = b["sub"]
    score = rec["score"]
    task = rec["run"]["task"]
    raw = s["intent"]
    final = s["protected"]
    valid = b["error"] is None and all(
        c <= u
        for c, u in zip(b["cost"], b["views"][-1]["packet"]["limits"], strict=True)
    )
    assert valid == score["valid"] and valid
    dx = score.get("reference")
    missing = []
    if dx:
        lo, hi = dx["threshold"]
        inside = []
        for label, c in dx["refs"].items():
            state = (
                "COMPATIBLE"
                if c["U"] <= lo
                else "EXCLUDED"
                if c["L"] > hi
                else "JUDGE_UNRESOLVED"
            )
            assert state == c["state"]
            if state == "COMPATIBLE":
                inside.append(label)
            if state == "JUDGE_UNRESOLVED":
                missing.append(label)
        assert (
            sorted(inside) == dx["confirmed"]
            and sorted(inside + missing) == dx["outer"]
        )

    def point(a):
        if not b["views"][-1]["packet"]["domain_ok"]:
            return a == "domain"
        if task == "diagnose":
            if missing:
                return None
            return (
                (a == "accept" and sorted(s["support"]) == sorted(inside))
                if inside
                else (a == s["choice"] == "missing")
            )
        if task == "predict":
            return (
                a == "accept"
                and score["rmse"] <= 0.022
                and score["worst"] <= 0.052
                and score["width"] <= 0.085
            )
        if a == "accept":
            data = score.get("independent", score.get("vetoed_control"))
            return bool(data) and passes(data)
        if score["reach"] == "UNRESOLVED":
            return None
        return score["reach"] == "INFEASIBLE" and a == "constraints"

    assert point(final) == score["success"]
    return point(raw), point(final), missing


def main(dest):
    if not __debug__:
        raise RuntimeError("必须启用断言")
    dest.mkdir(parents=True, exist_ok=False)
    root = A / "formal"
    plan = lines(A / "planned.jsonl")
    manifest = lines(root / "manifest.jsonl")
    stats = []
    unknown = []
    trace = []
    decisions = []
    counts = Counter()
    for job, m in zip(plan, manifest, strict=True):
        k = m["key"]
        assert k == job["key"]
        f = root / "shards" / (k + ".gz")
        assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha256"]
        rec = read(f)
        assert rec["key"] == k and all(v == m[field] for field, v in rec["run"].items())
        b = rec["client"]
        s = b["sub"]
        raw, out, un = recount(rec)
        v = b["views"][-1]
        assert v["stage"] == "final" and v["reply"] == s["intent"]
        is_local = m["actor"] == "local"
        model = [t for t in rec["calls"] if t[0] == "model"]
        if is_local:
            assert len(model) == len(b["views"])
            for call, view in zip(model, b["views"], strict=True):
                jobkey = call[1]["key"]
                req = read(root / "requests" / (jobkey + ".request.json.gz"))
                rp = read(root / "requests" / (jobkey + ".reply.json.gz"))
                assert json.loads(req["prompt"]) == dict(
                    step=view["stage"], **view["packet"]
                )
                assert rp["response"] == call[2] and json.loads(call[2]) == {
                    view["stage"]: view["reply"]
                }
        small = dict(
            key=k,
            group=m["group"],
            actor=m["actor"],
            task=m["task"],
            kind=m["kind"],
            domain=m["domain"],
            level=m["level"],
            repeat=m["repeat"],
        )
        stats.append(
            dict(
                **small,
                index=m["index"],
                raw=raw,
                out=out,
                changed=s["intent"] != s["protected"],
                fees=b["cost"],
            )
        )
        dx = rec["score"].get("reference")
        if is_local and dx and m["repeat"] == 0:
            packet = b["views"][1]["packet"]
            chi = {model["label"]: model["chi2"] for model in packet["models"]}
            near = sorted(
                label for label, value in chi.items() if value <= packet["tau"]
            )
            decisions.append(
                dict(
                    **small,
                    **{k: chi[k] for k in sorted(chi)},
                    tau=packet["tau"],
                    under_tau="|".join(near),
                    choice=s["choice"],
                    chosen_under_threshold=all(k in near for k in s["support"]),
                    intent=s["intent"],
                    confirmed="|".join(dx["confirmed"]),
                    resolved=dx["resolved"],
                    success=out,
                )
            )
        for label in un:
            ref = dx["refs"][label]
            w = ref["work"]
            unknown.append(
                dict(
                    **small,
                    label=label,
                    n=dx["n"],
                    L=ref["L"],
                    U=ref["U"],
                    lo=dx["threshold"][0],
                    hi=dx["threshold"][1],
                    boxes=w["boxes"],
                    next_level=8 * w["rounds"][-1][1],
                    cap=w["cap"],
                    reason=ref["why"],
                    evidence=dx["binding"],
                )
            )
        if (
            is_local
            or raw != out
            or m["state"] not in ("CORRECT_REJECT", "SUCCESS")
            or s.get("optimizer") == "CAP"
        ):
            checks = v["packet"]["checks"]
            trace.append(
                dict(
                    **small,
                    plan=s.get("plan"),
                    choice=s["choice"],
                    feasible=v["packet"]["feasible"],
                    worst=min(
                        (z for c in checks for z in c["margin"].values()), default=None
                    ),
                    intent=s["intent"],
                    protected=s["protected"],
                    raw_success=raw,
                    success=out,
                    verdict=m["state"],
                    reach=rec["score"].get("reach"),
                    cap=s.get("optimizer") == "CAP",
                    final_packet=v["sha"],
                )
            )
        counts["fit_starts"] += sum(len(x["starts"]) for x in b["fit"])
        counts["capped_starts"] += sum(
            t["status"] == 0 for x in b["fit"] for t in x["starts"]
        )
        counts["selected"] += len(s["support"])
        counts["selected_capped"] += sum(
            t["status"] == 0
            for t in s.get("candidates", [])
            if t["label"] in s["support"]
        )
        counts["diagnosed"] += dx is not None
        counts["truth_in_outer"] += bool(rec["score"].get("truth_in_outer"))
        counts["requests"] += len(model)
    summary = []
    for x in rows(A / "results/summary.csv"):
        track = x["track"]
        z = [
            r
            for r in stats
            if r["actor"] == x["actor"]
            and r["repeat"] == 0
            and (
                r["level"] == "main" and r["index"] < 4
                if track == "matched96"
                else r["level"] == track
            )
        ]
        passed = sum(t["out"] is True for t in z)
        unknown_n = sum(t["out"] is None for t in z)
        assert (len(z), passed, unknown_n) == tuple(
            int(x[t]) for t in ("n", "success", "judge_unknown")
        )
        assert [sum(t["fees"][i] for t in z) for i in range(4)] == [
            int(x[t]) for t in ("measured", "forward", "gradient", "frequency")
        ]
        for task in ("predict", "diagnose", "design", "all"):
            sub = [r for r in z if task in ("all", r["task"])]
            summary.append(
                dict(
                    track=track,
                    actor=x["actor"],
                    task=task,
                    n=len(sub),
                    before=sum(t["raw"] is True for t in sub),
                    after=sum(t["out"] is True for t in sub),
                    unknown=sum(t["out"] is None for t in sub),
                    veto=sum(t["changed"] for t in sub),
                    gained=sum(t["raw"] is False and t["out"] is True for t in sub),
                    lost=sum(t["raw"] is True and t["out"] is False for t in sub),
                )
            )
    table(dest / "gemma.csv", decisions)
    table(dest / "guard.csv", summary)
    table(dest / "review_cases.csv", trace)
    table(dest / "unknown.csv", unknown)
    counts["rows"] = len(stats)
    counts["distinct_id"] = len({r["key"] for r in stats})
    assert counts["rows"] == counts["distinct_id"] == 3984
    data = dict(counts)
    (dest / "counts.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(data)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
