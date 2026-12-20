"""Prespecified denominators. One bootstrap unit is one parent with all three tasks."""

from collections import Counter, defaultdict
from itertools import combinations
import numpy as np
from ..r3.io import need, read, table, save, sha
from .experiment import agenda, uid, DOMAINS, FAMILIES, METHODS, TASKS
from . import A


def extract(root, row):
    key = uid(row)
    r = read(root / "shards" / (key + ".gz"))
    b = r.get("client", {})
    sub = b.get("sub", {})
    s = r["score"]
    fields = [
        "success",
        "state",
        "scope",
        "intent",
        "protected",
        "accepted",
        "participant_uncertain",
        "valid",
        "budget",
        "veto",
        "insufficient",
        "false_unique",
        "excluded",
        "inadequate",
        "truth_in_outer",
        "reach",
        "unnecessary",
        "false_pass",
        "intent_false",
        "intent_no_candidate",
        "rmse",
        "worst",
        "judge_samples",
    ]
    summary = dict(row, key=key, **{k: s.get(k) for k in fields})
    models = [
        read(root / "requests" / (c[1]["key"] + ".reply.json.gz"))
        for c in r.get("calls", [])
        if c[0] == "model"
    ]
    ref = s.get("reference", {})
    info = list(ref.get("refs", {}).values())
    obs, forward, grad, points = b.get("cost", [0] * 4)
    return dict(
        summary,
        plan=sub.get("plan"),
        support=sub.get("support"),
        choice=sub.get("choice"),
        feasible=sub.get("feasible"),
        confirmed=ref.get("confirmed"),
        outer=ref.get("outer"),
        determined=ref.get("resolved"),
        unresolved_labels=sum(q["state"] == "JUDGE_UNRESOLVED" for q in info),
        boxes=sum(q["work"]["boxes"] for q in info),
        judge_search=sum(q["work"]["search_evals"] for q in info),
        measured=obs,
        forward=forward,
        gradient=grad,
        frequency=points,
        participant_fit_capped=sum(
            q["status"] == 0 for t in b.get("fit", []) for q in t["starts"]
        ),
        selected_fit_capped=sum(
            q["status"] == 0
            for q in sub.get("candidates", [])
            if q["label"] in sub.get("support", [])
        ),
        optimizer=sub.get("optimizer"),
        error=b.get("error") or r.get("error"),
        calls=len(models),
        tokens=sum(v.get("eval_count", 0) for v in models),
        prompt=sum(v.get("prompt_eval_count", 0) for v in models),
        inference_s=sum(v.get("total_duration", 0) for v in models) / 1e9,
        judge_s=r.get("judge_s", 0),
        client_cpu=b.get("cpu", 0),
        wall_s=r.get("total_s", 0),
    )


def summarize(rows):
    n = len(rows)
    count = lambda key: sum(bool(r[key]) for r in rows)
    total = lambda key: sum(r[key] or 0 for r in rows)
    passed = count("success")
    eligible = [r for r in rows if r["scope"] == "applicable"]
    un = sum(r["success"] is None for r in rows)
    designs = [r for r in eligible if r["task"] == "design"]
    dx = [r for r in eligible if r["task"] == "diagnose"]
    scored = [r for r in dx if r["determined"]]
    return dict(
        n=n,
        groups=len(set(r["group"] for r in rows)),
        success=passed,
        judge_unknown=un,
        determined=n - un,
        conditional=passed / (n - un) if n > un else None,
        lower=passed / n,
        upper=(passed + un) / n,
        diagnostic=len(dx),
        complete=len(scored),
        diagnostic_pass=sum(r["success"] is True for r in scored),
        extra_labels=total("unresolved_labels"),
        all_missing=count("inadequate"),
        insufficient=count("insufficient"),
        false_unique=count("false_unique"),
        wrong_exclusion=count("excluded"),
        accepted=count("accepted"),
        rejected=sum(r["accepted"] is False for r in rows),
        uncertain=count("participant_uncertain"),
        protected_veto=count("veto"),
        designs=len(designs),
        design_accept=sum(bool(r["accepted"]) for r in designs),
        false_pass=count("false_pass"),
        intent_accept=sum(r["intent"] == "accept" for r in designs),
        intent_false=count("intent_false"),
        no_candidate=count("intent_no_candidate"),
        solvable=sum(r["reach"] == "SOLVABLE" for r in designs),
        unnecessary=count("unnecessary"),
        invalid=sum(not r["valid"] for r in rows),
        timeout=sum(r["state"] == "TIMEOUT" for r in rows),
        infra=sum(r["state"] == "INFRA" for r in rows),
        budget_violations=sum(r["budget"] is False for r in rows),
        fit_cap=total("participant_fit_capped"),
        selected_cap=total("selected_fit_capped"),
        opt_cap=sum(r["optimizer"] == "CAP" for r in rows),
        **{
            k: total(k)
            for k in [
                "measured",
                "forward",
                "gradient",
                "frequency",
                "judge_samples",
                "boxes",
                "judge_search",
                "client_cpu",
                "judge_s",
                "wall_s",
                "calls",
                "tokens",
                "prompt",
                "inference_s",
            ]
        },
    )


def pairs(data, track, lhs, rhs):
    keyed = lambda m: {(x["group"], x["task"]): x for x in data if x["actor"] == m}
    a, b = keyed(lhs), keyed(rhs)
    need(set(a) == set(b), "PAIR")
    common = [
        k for k in a if a[k]["success"] is not None and b[k]["success"] is not None
    ]
    strata = []
    diffs = []
    for family in FAMILIES:
        for scenario in DOMAINS:
            sub = []
            for g in sorted(
                {
                    z["group"]
                    for z in a.values()
                    if z["kind"] == family and z["domain"] == scenario
                }
            ):
                v = [k for k in common if k[0] == g]
                x = sum(int(a[k]["success"]) - int(b[k]["success"]) for k in v)
                lo = sum(
                    int(bool(a[g, t]["success"])) - int(b[g, t]["success"] is not False)
                    for t in TASKS
                )
                hi = sum(
                    int(a[g, t]["success"] is not False) - int(bool(b[g, t]["success"]))
                    for t in TASKS
                )
                sub.append([x, len(v), lo, hi])
                diffs.append(
                    dict(
                        track=track,
                        lhs=lhs,
                        rhs=rhs,
                        kind=family,
                        domain=scenario,
                        group=g,
                        n=3,
                        common=len(v),
                        net=x,
                        low=lo,
                        high=hi,
                    )
                )
            strata.append(sub)
    rng = np.random.default_rng(311973)
    m = np.array(strata)
    draw = sum(
        layer[rng.integers(len(layer), size=(10000, len(layer)))].sum(axis=1)
        for layer in m
    )
    den = len(a)
    point = m.sum(axis=(0, 1))
    ok = draw[:, 1] > 0
    interval = (
        np.quantile(draw[ok, 0] / draw[ok, 1], [0.025, 0.975])
        if ok.any()
        else [None, None]
    )
    stat = dict(
        track=track,
        lhs=lhs,
        rhs=rhs,
        n=den,
        groups=len(diffs),
        common=len(common),
        common_groups=sum(bool(q["common"]) for q in diffs),
        left_only=sum(a[k]["success"] and not b[k]["success"] for k in common),
        right_only=sum(b[k]["success"] and not a[k]["success"] for k in common),
        delta=point[0] / point[1] if point[1] else None,
        low=interval[0],
        high=interval[1],
        full_min=point[2] / den,
        full_max=point[3] / den,
    )
    return stat, diffs


def export(root, dest):
    all_rows = [extract(root, r) for r in agenda("formal")]
    dest.mkdir(exist_ok=True, parents=True)
    table(dest / "episodes.csv", all_rows)
    full = [r for r in all_rows if not r["repeat"] and r["level"] == "main"]
    tracks = dict(
        main=[r for r in full if r["actor"] != "local"],
        matched96=[r for r in full if r["index"] < 4],
        low=[r for r in all_rows if r["level"] == "low"],
        high=[r for r in all_rows if r["level"] == "high"],
    )
    summaries = []
    strata = []
    paired = []
    diffs = []
    for track, group in tracks.items():
        actors = sorted({r["actor"] for r in group})
        for actor in actors:
            block = [r for r in group if r["actor"] == actor]
            summaries.append(dict(track=track, actor=actor, **summarize(block)))
            for task in TASKS:
                for domain in (*DOMAINS, "all"):
                    for kind in (*FAMILIES, "all"):
                        y = [
                            r
                            for r in block
                            if r["task"] == task
                            and domain in (r["domain"], "all")
                            and kind in (r["kind"], "all")
                        ]
                        strata.append(
                            dict(
                                track=track,
                                actor=actor,
                                task=task,
                                domain=domain,
                                kind=kind,
                                **summarize(y),
                            )
                        )
        for rhs, lhs in combinations(actors, 2):
            v, x = pairs(group, track, lhs, rhs)
            paired.append(v)
            diffs.extend(x)
    table(dest / "summary.csv", summaries)
    table(dest / "strata.csv", strata)
    table(dest / "paired.csv", paired)
    table(dest / "groups.csv", diffs)
    first = {(r["group"], r["task"]): r for r in full if r["actor"] == "local"}
    repeated = []
    for r in all_rows:
        if r["repeat"]:
            t = first[r["group"], r["task"]]
            repeated.append(
                dict(
                    key=r["key"],
                    first=t["key"],
                    group=r["group"],
                    task=r["task"],
                    **{
                        k: r[k] != t[k]
                        for k in ["plan", "choice", "intent", "protected", "success"]
                    },
                )
            )
    table(dest / "repeats.csv", repeated)
    result = summarize(all_rows)
    save(dest / "totals.json", result)
    return result
