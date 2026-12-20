"""Reduce first submissions to paired, group-weighted statistics and descriptive counts."""

import collections
import numpy as np
from .io import table, read, save, need
from .protocol import schedule, uid, FAMILIES, DOMAINS, METHODS, TASKS


def mean(v):
    return float(np.mean(v)) if len(v) else None


def stats(rows):
    def pair(k, eligible):
        v = [t for t in rows if eligible(t)]
        return {k + "_k": sum(int(bool(t.get(k))) for t in v), k + "_n": len(v)}

    out = dict(
        n=len(rows),
        passed=sum(int(x["success"]) for x in rows),
        valid=sum(x["valid"] for x in rows),
        budget_ok=sum(x["budget_ok"] for x in rows),
        tool_ok=sum(x["tool_ok"] for x in rows),
        physical_failed=sum(x["state"] == "PHYSICAL_FAIL" for x in rows),
        correct_reject=sum(x["state"] == "CORRECT_REJECT" for x in rows),
        fallback=sum(x["fallback"] for x in rows),
    )
    for k in [
        "success",
        "measurements",
        "forward",
        "gradients",
        "points",
        "elapsed_s",
        "gradient_s",
        "rmse",
        "worst",
        "width",
        "coverage",
        "simultaneous",
        "calls",
        "tokens",
    ]:
        out["mean_" + k] = mean([x[k] for x in rows if x.get(k) != None])
    out.update(pair("false_unique", lambda r: r.get("ambiguous")))
    out.update(pair("retained", lambda r: r.get("ambiguous")))
    out.update(
        pair(
            "excluded",
            lambda r: r["task"] == "diagnose" and r.get("scope") == "applicable",
        )
    )
    out.update(pair("mismatch_alarm", lambda r: r.get("extra_visible")))
    out.update(
        pair(
            "false_pass",
            lambda r: r["task"] == "design" and r["accepted"] and r["valid"],
        )
    )
    out.update(
        pair("accepted", lambda r: r["task"] == "design" and r["scope"] == "applicable")
    )
    out.update(pair("unnecessary", lambda r: r.get("reach") == "SOLVABLE"))
    return out


def reduce_one(r, f):
    row = r["run"]
    s = r["score"]
    b = r.get("client", {})
    t = b.get("sub", {})
    requests = [v for k, v, _ in r.get("calls", []) if k == "model"]
    gen = [read(f / "requests" / (v["key"] + ".reply.json.gz")) for v in requests]
    cost = b.get("cost", [0] * 4)
    primary = t.get("primary_cost", cost)
    ans = dict(
        key=r["key"],
        **row,
        **{
            k: s.get(k)
            for k in [
                "state",
                "success",
                "valid",
                "accepted",
                "scope",
                "rmse",
                "points",
                "worst",
                "width",
                "coverage",
                "simultaneous",
                "ambiguous",
                "excluded",
                "retained",
                "false_unique",
                "extra_visible",
                "mismatch_alarm",
                "reach",
                "false_pass",
                "unnecessary",
                "judge_samples",
            ]
        },
        budget_ok=s.get("budget", False),
        tool_ok="client" in r and b.get("error") is None,
        plan=t.get("plan"),
        reason=t.get("reason"),
        support=t.get("support", []),
        error=r.get("error") or b.get("error"),
        fallback=b.get("fallback", 0),
        measurements=primary[0],
        forward=primary[1],
        gradients=primary[2],
        samples=primary[3],
        gross=cost,
        elapsed_s=r.get("total_s"),
        participant_cpu=b.get("cpu"),
        judge_s=r.get("judge_s"),
        **b.get("reduced", {}),
        calls=len(gen),
        tokens=sum(e.get("eval_count", 0) for e in gen),
        prompt_tokens=sum(e.get("prompt_eval_count", 0) for e in gen),
        inference_s=sum(e.get("total_duration", 0) for e in gen) / 1e9,
    )
    return ans


def paired(rows, l, r, measure="success"):
    a = {(v["group"], v["task"]): v for v in rows if v["actor"] == l}
    b = {(v["group"], v["task"]): v for v in rows if v["actor"] == r}
    need(set(a) == set(b), "PAIR")
    dy = collections.defaultdict(lambda: collections.defaultdict(list))
    for k, v in a.items():
        dy[v["kind"], v["domain"]][k[0]].append(
            float(v[measure]) - float(b[k][measure])
        )
    x = np.array([[np.mean(d) for d in groups.values()] for groups in dy.values()])
    rng = np.random.default_rng(31007)
    draws = np.zeros(10000)
    for layer in x:
        draws += rng.choice(layer, (10000, len(layer))).mean(axis=1) / len(x)
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return dict(
        lhs=l,
        rhs=r,
        statistic=measure,
        groups=x.size,
        delta=x.mean(),
        lo=lo,
        hi=hi,
        n=len(a),
        left_only=sum(v["success"] and not b[k]["success"] for k, v in a.items()),
        right_only=sum(not v["success"] and b[k]["success"] for k, v in a.items()),
    )


def summarize(a, dest):
    f = a / "formal"
    out = []
    controls = []
    repeat = {}
    first = {}
    for row in schedule("formal", 4):
        key = uid(row)
        r = read(f / "shards" / (key + ".gz"))
        s = r["score"]
        c = r.get("client", {})
        t = c.get("sub", {})
        rec = reduce_one(r, f)
        out.append(rec)
        if row["actor"] == "local":
            group = row["group"], row["task"]
            v = dict(
                plan=t.get("plan"),
                decision=t.get("decision"),
                support=t.get("support"),
                reason=t.get("reason"),
            )
            if not row["repeat"]:
                first[group] = (v, s["success"])
            else:
                repeat[key] = dict(
                    group=group[0],
                    task=group[1],
                    rep=row["repeat"],
                    changed=v != first[group][0],
                    flip=s["success"] != first[group][1],
                    initial=first[group][0],
                    new=v,
                )
        for role, u in s.get("controls", {}).items():
            choice = t["controls"][role]
            controls.append(
                dict(
                    group=row["group"],
                    kind=row["kind"],
                    domain=row["domain"],
                    method=role,
                    accepted=u["accepted"],
                    success=u["success"],
                    false_pass=u["false_pass"],
                    cost=choice["cost"],
                    trim=choice["design"]["trim"],
                    feasible=s["reach"],
                )
            )
        if "controls" in s:
            op_count = sum(len(x["profiles"]) for x in t["checks"])
            gr = len(t["trace"]) * len(t["support"])
            controls.append(
                dict(
                    group=row["group"],
                    kind=row["kind"],
                    domain=row["domain"],
                    method="set",
                    accepted=s["accepted"],
                    success=s["success"],
                    false_pass=s.get("false_pass", False),
                    cost=[0, gr + op_count, gr, 17 * gr + 318 * op_count],
                    trim=t["trim"],
                    feasible=s["reach"],
                )
            )
    table(dest / "episodes.csv", out)
    table(dest / "design.csv", controls)
    table(dest / "repeat.csv", list(repeat.values()))
    primary = [v for v in out if v["repeat"] == 0]
    vmain = [v for v in primary if v["level"] == "main" and v["actor"] != "local"]
    summary = []
    comparisons = []
    strata = []
    for mode, subset in [
        ("main", vmain),
        ("subset", [v for v in primary if v["index"] < 4 and v["level"] == "main"]),
    ] + [(m, [v for v in primary if v["level"] == m]) for m in ("low", "high")]:
        for method in list(METHODS) + (["local"] if mode == "subset" else []):
            vs = [v for v in subset if v["actor"] == method]
            summary.append(dict(track=mode, method=method, **stats(vs)))
            for k in FAMILIES:
                for s in DOMAINS:
                    for task in TASKS:
                        strata.append(
                            dict(
                                track=mode,
                                method=method,
                                kind=k,
                                scenario=s,
                                task=task,
                                **stats(
                                    [
                                        v
                                        for v in vs
                                        if v["kind"] == k
                                        and v["domain"] == s
                                        and v["task"] == task
                                    ]
                                ),
                            )
                        )
        for l, r in [("F3", "F1"), ("F2", "F1"), ("F1", "F0")] + (
            [("local", m) for m in METHODS] if mode == "subset" else []
        ):
            for q in ["success", "measurements", "forward"]:
                comparisons.append(dict(track=mode, **paired(subset, l, r, q)))
    table(dest / "summary.csv", summary)
    table(dest / "strata.csv", strata)
    table(dest / "paired.csv", comparisons)
    by = collections.defaultdict(dict)
    for r in vmain:
        by[r["group"], r["task"]][r["actor"]] = r
    table(
        dest / "paired_groups.csv",
        [
            dict(
                group=g,
                task=t,
                kind=h["F1"]["kind"],
                scenario=h["F1"]["domain"],
                **{
                    k + "_vs_F1": int(v["success"]) - int(h["F1"]["success"])
                    for k, v in h.items()
                },
            )
            for (g, t), h in by.items()
        ],
    )
    ctrl = {}
    for method in ("nominal", "point", "set"):
        z = [r for r in controls if r["method"] == method]
        ctrl[method] = dict(
            n=len(z),
            accepted=sum(v["accepted"] for v in z),
            false_pass=sum(v["false_pass"] for v in z),
            passed=sum(v["success"] for v in z),
            cost=np.sum([v["cost"] for v in z], axis=0),
        )
    info = dict(
        gross=np.sum([r["gross"] for r in out], axis=0),
        design=ctrl,
        repeats=len(repeat),
        changed=sum(v["changed"] for v in repeat.values()),
        flipped=sum(v["flip"] for v in repeat.values()),
        totals={
            k: sum(v.get(k) or 0 for v in out)
            for k in (
                "elapsed_s",
                "participant_cpu",
                "judge_s",
                "judge_samples",
                "gradient_s",
                "primitives",
                "transfer_elements",
                "tokens",
                "prompt_tokens",
                "inference_s",
                "calls",
            )
        },
    )
    save(dest / "totals.json", info)
    return info
