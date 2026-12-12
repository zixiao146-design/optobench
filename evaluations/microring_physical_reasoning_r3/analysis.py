"""Group-paired public analysis. Only scored tables are read. Never run inference."""

import argparse
import csv
import gzip
import io
from itertools import combinations
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
from statistics import fmean
from .common import (
    HERE,
    RESULTS,
    PRIMARY,
    BRIDGE,
    PLANS,
    KINDS,
    report,
    require,
    read,
    write,
)
from .contrasts import forced, interval, paired, tests
from .matrix import OOD, output
from .schedule import PROBES

NAMES = ["Q-A", "Q-B", "Q-C", "Q-D0", "Q-D", "Q-E"]
BASES = ["B" + str(i) for i in range(7)]
ANCHORS = ["B5", "B6", *NAMES]
EVIDENCE = ("identified", "ambiguous", "insufficient")
ERR = [f"F{i}" for i in range(1, 11)]
bound = lru_cache(None)(interval)


def dump(path, rows):
    stream = io.StringIO()
    w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    write(path, stream.getvalue().encode())


def count(k, n):
    ci = bound(k, n)
    return dict(
        k=k,
        n=n,
        rate=k / n if n else None,
        lo=ci[0] if ci else None,
        hi=ci[1] if ci else None,
    )


def rate(rows, key):
    return count(sum(int(r[key]) for r in rows), len(rows))


def table(path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        yield from csv.DictReader(f)


def sub(rows, **kwargs):
    return [r for r in rows if all(r[k] == v for k, v in kwargs.items())]


def vals(rows, key):
    return [float(r[key]) for r in rows if r[key] != ""]


def yes(rows, key):
    return [r for r in rows if r[key] == "1"]


def avg(rows, key):
    a = vals(rows, key)
    return fmean(a) if a else None


def coverage(rows):
    return count(*forced(rows))


def match(x, y):
    require([r["group"] for r in x] == [r["group"] for r in y], "unpaired device list")
    return list(zip(x, y))


def diff(x, y, key):
    a = match(x, y)
    if not a:
        return {"n": 0, "delta": None, "ci95": None}
    return paired([float(r[key]) - float(s[key]) for r, s in a])


def summary(rows):
    old = rows[0]["arm"] in ("Qold", "B2")
    s = sub(rows, kind="single")
    v = yes(rows, "valid")
    pos = yes(rows, "eligible")
    neg = sub(s, sufficient="0")
    cov = yes(s, "covered")
    both = [r for r in rows if {"split", "neighbor"}.issubset(r["support"].split("|"))]
    multi = [r for r in rows if r["evidence"] != "identified"]
    near = sub(rows, kind="neighbor")
    unique = yes(rows, "covered")
    out = dict(
        valid=rate(rows, "valid"),
        alarm=rate(rows, "alarm"),
        eligible=rate(rows, "eligible"),
        visible=rate(pos, "visible"),
        recall=rate(pos, "alarm"),
        visible_recall=rate(yes(pos, "visible"), "alarm"),
        all_split=rate(sub(rows, kind="split"), "alarm"),
        single_fp=rate(s, "alarm"),
        single_accepted=count(len(sub(s, adequate="yes")), len(s)),
        branch=rate(s, "branch_ok"),
        sufficient_correct=rate(yes(s, "sufficient"), "direction_correct"),
        sufficient_coverage=rate(yes(s, "sufficient"), "covered"),
        dual=rate(neg, "dual"),
        unsupported=rate(neg, "covered"),
        native_coverage=rate(s, "covered"),
        native_risk=rate(cov, "direction_loss"),
        direction_only_error=count(
            len(cov) - sum(int(r["direction_correct"]) for r in cov), len(cov)
        ),
        half_risk=coverage(s),
        p_half_unique=rate(yes(v, "half"), "covered"),
        half_among_unique=rate(unique, "half"),
        p_conflict=rate(unique, "contradiction"),
        mismatch_and_branch=rate(rows, "joint_conflict"),
    )
    if not old:
        out.update(
            shape=rate([r for r in rows if r["shape_ok"] != ""], "shape_ok"),
            adequate=rate(rows, "adequate_ok"),
            mismatch=rate(sub(rows, gold_adequate="no"), "alarm"),
            logical_conflict=rate(rows, "logical_conflict"),
            mechanism=rate(rows, "mechanism_ok"),
            strict_set=rate(rows, "set_exact"),
            unsupported_mechanism=rate(multi, "mechanism_unique"),
            twin_unique=rate(both, "mechanism_unique"),
            neighbor_as_split=count(len(sub(near, assigned="split")), len(near)),
            neighbor_wrong_unique=count(
                sum(r["assigned"] in ("split", "single") for r in near), len(near)
            ),
            neighbor_as_split_id=count(
                len(sub(near, assigned="split", evidence="identified")),
                len(sub(near, evidence="identified")),
            ),
            split_as_split=rate(
                sub(rows, kind="split", evidence="identified"), "physical_winner"
            ),
        )
        for key in EVIDENCE:
            t = sub(rows, evidence=key)
            out["mech_" + key] = rate(t, "mechanism_ok")
            out["valid_" + key] = rate(t, "valid")
    return out


def grouped(source, size):
    g = defaultdict(list)
    ids = []
    for f in ("sealed-numeric.csv.gz", "models.csv.gz"):
        for r in table(source / f):
            panel, scheme, arm, variant = (
                r["panel"],
                r["plan"],
                r["arm"],
                r.get("variant", ""),
            )
            if panel == "sealed" and scheme == PRIMARY and arm == "B6":
                ids.append(r["group"])
            if scheme in ("noise", "rescan"):
                scheme, variant = PRIMARY, scheme
            g[panel, scheme, arm, variant].append(r)
    rank = {uid: i for i, uid in enumerate(ids)}
    require(len(rank) == len(ids) == 5000, "wrong group count")
    for (panel, plan, arm, v), rows in g.items():
        if panel == "sealed":
            rows.sort(key=lambda r: rank[r["group"]])
            if not v and arm not in BASES and plan == PRIMARY:
                require([r["group"] for r in rows] == ids[:size], "main not paired")
        else:
            rows.sort(key=lambda r: r["group"])
    return g


def bridges(g, n):
    q0, q1, r0, r1 = [
        g["sealed", m, arm, ""][:n] for arm in ("Qold", "B2") for m in (BRIDGE, PRIMARY)
    ]
    for x in [q1, r0, r1]:
        match(q0, x)
    cross = Counter()
    extra = Counter()
    pairs = []
    for a, b, c, d in zip(q0, q1, r0, r1):
        require(
            a["eligible"] == b["eligible"] == c["eligible"] == d["eligible"],
            "target changed",
        )
        require(
            a["input_hash"] == c["input_hash"] and b["input_hash"] == d["input_hash"],
            "power changed",
        )
        require(
            a["legacy_hash"] == c["legacy_hash"]
            and b["legacy_hash"] == d["legacy_hash"],
            "table changed",
        )
        x, y, z, w = (int(t["alarm"]) for t in (a, b, c, d))
        if a["eligible"] == "1":
            cross[a["visible"] + b["visible"], f"{x}{y}", f"{z}{w}"] += 1
            for k, e in dict(
                q_recovery=y > x,
                rule_recovery=w > z,
                both_gain=y > x and w > z,
                rule_gain_q_miss=w > z and not y,
                q_loss=y < x,
                q_new_visible_loss=y < x and b["visible"] > a["visible"],
                q_new_visible_miss=b["visible"] > a["visible"] and not y,
                q_both_visible_both_miss=a["visible"] == b["visible"] == "1"
                and not x
                and not y,
                invalid=any(t["valid"] == "0" for t in (a, b)),
            ).items():
                extra[k] += int(e)
        pairs.append(
            dict(
                group=a["group"],
                kind=a["kind"],
                eligible=a["eligible"],
                visible0=a["visible"],
                visible1=b["visible"],
                q0=x,
                q1=y,
                r0=z,
                r1=w,
                dq=y - x,
                dr=w - z,
                interaction=(y - x) - (w - z),
                q0_unique=a["covered"],
                q1_unique=b["covered"],
                q0_p_conflict=a["contradiction"],
                q1_p_conflict=b["contradiction"],
            )
        )
    pos = [p for p in pairs if p["eligible"] == "1"]
    detail = {}
    for v in ("00", "01", "10", "11", "all"):
        ss = [p for p in pos if v == "all" or p["visible0"] + p["visible1"] == v]
        out = {
            k: count(sum(p[k] for p in ss), len(ss)) for k in ("q0", "q1", "r0", "r1")
        }
        for col in ("q", "r"):
            for k in ("00", "01", "10", "11"):
                out[col + k] = count(
                    sum(str(p[col + "0"]) + str(p[col + "1"]) == k for p in ss), len(ss)
                )
        detail[v] = out
    return pairs, dict(
        eligible=len(pos),
        patterns=[
            dict(visible=v, q=q, rule=r, n=n) for (v, q, r), n in sorted(cross.items())
        ],
        events=extra,
        visibility=detail,
    )


def binary_contrasts(m):
    comparisons = [
        ("Q-B", "Q-A"),
        ("Q-C", "Q-B"),
        ("Q-E", "Q-B"),
        ("Q-C", "Q-E"),
        ("Q-D", "Q-C"),
        ("Q-D", "Q-D0"),
        ("Q-D", "B6"),
        ("Q-C", "B6"),
        ("Q-C", "B5"),
        ("Q-D", "B5"),
        ("B6", "B5"),
    ]
    comparisons.extend(("J-" + x, "Q-" + x) for x in "ABCDE")
    results = {}
    for a, b in comparisons:
        contrast = {}
        for key in (
            "mechanism_ok",
            "set_exact",
            "adequate_ok",
            "branch_ok",
            "direction_correct",
            "valid",
            "shape_ok",
            "rmse",
            "field_rmse",
            "brier",
            "seconds",
            "alarm",
            "unsupported",
            "unsupported_mechanism",
        ):
            x, y = m[a], m[b]
            if key == "alarm":
                x, y = yes(x, "eligible"), yes(y, "eligible")
            if key == "direction_correct":
                x, y = yes(x, "sufficient"), yes(y, "sufficient")
            if key == "unsupported":
                x, y = (sub(w, sufficient="0", kind="single") for w in (x, y))
            if key == "unsupported_mechanism":
                x, y = ([r for r in w if r["evidence"] != "identified"] for w in (x, y))
            x, y = ([r for r in w if r[key] != ""] for w in (x, y))
            if x:
                contrast[key] = diff(x, y, key)
        for value in EVIDENCE:
            x, y = (sub(m[u], evidence=value) for u in (a, b))
            if x:
                contrast[value] = diff(x, y, "mechanism_ok")
        results[a + "_" + b] = contrast
    return results


def errors(m):
    out = []
    for name in NAMES:
        rows = m[name]
        flags = [set(r["flags"].split("|")) - {""} for r in rows]
        active = [
            f
            for f in ERR[2:]
            if (f != "F8" or name == "Q-D")
            and (f != "F6" or name in ("Q-C", "Q-D", "Q-D0"))
        ]
        for tag in ERR:
            n = len(rows) if tag in active else 0
            out.append(
                dict(
                    arm=name,
                    tag=tag,
                    **count(sum(tag in x for x in flags) if n else 0, n),
                )
            )
        for f, h in combinations(active, 2):
            out.append(
                dict(
                    arm=name,
                    tag=f + "+" + h,
                    **count(sum(f in x and h in x for x in flags), len(rows)),
                )
            )
    return out


def stress(g, m):
    changes = []
    for variant in PROBES + ("thinking",):
        for arm in ("Q-C", "B6") if variant in ("noise", "rescan") else ("Q-C",):
            y = g["sealed", PRIMARY, arm, variant]
            x = m[arm][: len(y)]
            pair = match(x, y)
            require(len(y) == 80, "bad probe schedule")
            mask = [(a, b) for a, b in pair if a["valid"] == b["valid"] == "1"]
            for key in (
                "branch",
                "p",
                "shape",
                "adequate",
                "mechanisms",
                "valid",
                "all_decisions",
                "mechanism_ok",
                "reply_hash",
            ):

                def change(a, b):
                    if key == "all_decisions":
                        return any(
                            a[c] != b[c]
                            for c in ("branch", "shape", "adequate", "mechanisms")
                        )
                    if key == "p":
                        return float(a[key]) != float(b[key])
                    return a[key] != b[key]

                if arm == "B6" and key == "reply_hash":
                    continue
                if key == "reply_hash":
                    continue  # envelopes contain timings
                sample = pair if key in ("valid", "mechanism_ok") else mask
                changes.append(
                    dict(
                        arm=arm,
                        variant=variant,
                        field=key,
                        **count(sum(change(a, b) for a, b in sample), len(sample)),
                        new_valid=len(yes(y, "valid")),
                        old_valid=len(yes(x, "valid")),
                        n_pairs=len(pair),
                        old_ok=len(yes(x, "mechanism_ok")),
                        new_ok=len(yes(y, "mechanism_ok")),
                        gained=sum(
                            a["mechanism_ok"] < b["mechanism_ok"] for a, b in pair
                        ),
                        lost=sum(
                            a["mechanism_ok"] > b["mechanism_ok"] for a, b in pair
                        ),
                        seconds=avg(y, "seconds"),
                    )
                )
    return changes


def build(source, out):
    size = read(HERE / "freeze.json")["size"]["main"]
    g = grouped(source, size)
    m = {
        a: rows[:size]
        for (p, scheme, a, v), rows in g.items()
        if p == "sealed" and scheme == PRIMARY and not v
    }
    pairs, bridge = bridges(g, size)
    for arm, rows in m.items():
        for rec, r in match(pairs, rows):
            if arm not in ("Qold", "B2"):
                rec[arm + "_ok"] = r["mechanism_ok"]
                rec[arm + "_rmse"] = r["rmse"]
    for r in pairs:
        for a, b in [
            ("Q-C", "Q-E"),
            ("Q-D", "B6"),
            ("Q-C", "B6"),
            ("Q-B", "Q-A"),
            ("Q-C", "Q-B"),
            ("Q-D", "Q-C"),
        ]:
            r[a + "-" + b] = int(r[a + "_ok"]) - int(r[b + "_ok"])
    output(out / "paired.csv.gz", pairs)
    primary = tests(
        *[[p[k] for p in pairs] for k in ("q0", "q1", "r0", "r1")],
        [int(p["eligible"]) for p in pairs],
        *[vals(m[name], "mechanism_ok") for name in ("Q-C", "Q-E", "Q-D", "B6")],
    )
    report(out / "bridge.json", bridge)
    report(
        out / "comparisons.json", dict(primary=primary, exploratory=binary_contrasts(m))
    )
    dump(out / "robustness.csv", stress(g, m))
    dump(out / "error_rates.csv", errors(m))
    metrics = []
    curves = []
    continuous = []
    conf = []
    costs = []
    stats = {}
    fail = []
    observations = {}
    for (panel, plan, arm, variant), rows in sorted(g.items()):
        if arm.startswith("Q"):
            for r in rows:
                if r["error"]:
                    fail.append(
                        {
                            k: r[k]
                            for k in (
                                "group",
                                "panel",
                                "plan",
                                "arm",
                                "variant",
                                "error",
                                "calls",
                                "seconds",
                                "reply_hash",
                            )
                        }
                    )
        views = []
        if panel == "sealed":
            if arm.startswith("B") and not variant:
                views.append(("numeric", rows))
            views.append(("main" if not variant else "stress", rows[:size]))
        else:
            views.append((panel, rows))
        for scope, sample in views:
            label = dict(scope=scope, plan=plan, arm=arm)
            if scope != "numeric":
                costs.append(
                    {
                        **label,
                        "variant": variant,
                        "additive": int(arm.startswith("Q") and arm != "Q-D0"),
                        "n": len(sample),
                        **{
                            k: sum(vals(sample, k))
                            for k in (
                                "calls",
                                "tools",
                                "seconds",
                                "tool_seconds",
                                "prompt_tokens",
                                "output_tokens",
                                "diagnostic",
                                "unique",
                                "monitor",
                                "locate",
                                "calibration",
                                "extra",
                            )
                        },
                        "actions": " ".join(
                            k + "=" + str(v)
                            for k, v in sorted(
                                Counter(
                                    r["action"] for r in sample if r["action"]
                                ).items()
                            )
                        ),
                    }
                )

            z = summary(sample)
            main = scope == "main" and plan == PRIMARY
            if main:
                stats[arm] = z
            if variant:
                label["scope"] = "stress-" + variant

            def insert(view, rows, z):
                for key, metric in z.items():
                    metrics.append({**label, "view": view, "indicator": key, **metric})
                for key in (
                    "brier",
                    "width_ae",
                    "center_ae",
                    "rmse",
                    "field_rmse",
                    "seconds",
                    "tool_seconds",
                ):
                    values = vals(rows, key)
                    continuous.append(
                        {
                            **label,
                            "view": view,
                            "indicator": key,
                            "n": len(values),
                            "mean": fmean(values) if values else None,
                        }
                    )

            insert("all", sample, z)
            if main:
                singles = sub(sample, kind="single")
                for i in range(1, 101):
                    curves.append(
                        dict(
                            arm=arm,
                            fraction=i / 100,
                            **count(*forced(singles, i / 100)),
                        )
                    )
            if main and arm in ANCHORS:
                for key in ("phase", "stratum", "resolution", "lsb"):
                    for value in sorted({r[key] for r in sample}):
                        group = sub(sample, **{key: value})
                        insert(key + "=" + value, group, summary(group))
            if (main or scope in OOD) and arm not in ("B2", "Qold"):
                for truth in KINDS:
                    family = sub(sample, kind=truth)
                    for evidence in ("all", *EVIDENCE):
                        t = (
                            family
                            if evidence == "all"
                            else sub(family, evidence=evidence)
                        )
                        for vote in (*KINDS, "abstain", "multiple", "invalid"):
                            conf.append(
                                {
                                    **label,
                                    "kind": truth,
                                    "evidence": evidence,
                                    "assigned": vote,
                                    **count(len(sub(t, assigned=vote)), len(t)),
                                }
                            )
    for plan in PLANS[1:]:
        sample = g["sealed", plan, "Q-C", ""]
        baseline = m["Q-C"][: len(sample)]
        observations[plan] = {
            k: diff(sample, baseline, k)
            for k in ("valid", "mechanism_ok", "adequate_ok", "rmse", "seconds")
        }
        observations[plan]["registered_alarm"] = diff(
            yes(sample, "eligible"), yes(baseline, "eligible"), "alarm"
        )
        for key in ("mechanism_ok", "adequate_ok", "rmse"):
            observations[plan]["B6_" + key] = diff(
                g["sealed", plan, "B6", ""][: len(sample)], m["B6"][: len(sample)], key
            )
    report(out / "auxiliary.json", observations)
    dump(out / "metrics.csv", metrics)
    dump(out / "means.csv", continuous)
    dump(out / "confusion.csv", conf)
    dump(out / "risk_coverage.csv", curves)
    require(
        sum(r["calls"] for r in costs if r["additive"])
        == read(source / "ledger.json")["requests"],
        "billing failed",
    )
    dump(out / "costs.csv", costs)
    report(out / "invalid.json", fail)
    # Raw text equality avoids comparing reply envelopes (contain dates and times).
    texts = defaultdict(dict)
    with gzip.open(source / "responses.jsonl.gz", "rt") as stream:
        import json

        for line in stream:
            rec = json.loads(line)
            if (
                rec["panel"] == "sealed"
                and rec["arm"] == "Q-C"
                and rec["plan"] == PRIMARY
            ):
                texts[rec["group"]][rec["variant"]] = rec["replies"]["Q-C"]["raw"]
    pos = defaultdict(list)
    for r in m["Q-C"]:
        j = int(r["order"])
        names = KINDS[j // 2 :] + KINDS[: j // 2]
        pos[names[-1 if j % 2 else 0]].append(r)
    choice = {}
    for k, v in pos.items():
        choice[k] = dict(
            votes={
                c: count(len(sub(v, assigned=c)), len(v))
                for c in (*KINDS, "multiple", "abstain", "invalid")
            },
            mechanism=rate(v, "mechanism_ok"),
        )
    compare = {
        k: count(
            sum(t[""] == t[k] for t in texts.values() if k in t),
            sum(k in t for t in texts.values()),
        )
        for k in ("repeat", "swap")
    }
    report(out / "display.json", dict(first=choice, same_raw=compare))
    # Recheck independent counts where the public verifier has already run.
    if (source / "independent.json").exists():
        ind = read(source / "independent.json")
        for a, c in ind["mechanism_ok"].items():
            require(
                all(stats[a]["mechanism"][k] == v for k, v in c.items()),
                "independent mechanism mismatch",
            )
        for a, by_plan in ind["split_eligible_alarm"].items():
            for plan, c in by_plan.items():
                key = ("q" if a == "Qold" else "r") + ("1" if plan == PRIMARY else "0")
                require(
                    all(bridge["visibility"]["all"][key][k] == v for k, v in c.items()),
                    "independent bridge mismatch",
                )
    print(
        "matched groups",
        size,
        "registered",
        bridge["eligible"],
        "metrics",
        len(metrics),
        "invalid rows",
        len(fail),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=RESULTS)
    p.add_argument("--out", type=Path, default=RESULTS)
    args = p.parse_args()
    build(args.input, args.out)
