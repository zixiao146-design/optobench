"""Exploratory audit of mechanism sets, abstention and order sensitivity, after scoring."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .common import RESULTS, PRIMARY, BRIDGE, report, require, KINDS
from .analysis import table, rate, sub, count, match, EVIDENCE, NAMES
from .contrasts import paired, forced
from .matrix import OOD

PAIR = "neighbor|split"


def cross(rows):
    q = [a for a, b in rows]
    b = [b for a, b in rows]
    diff = [int(a["mechanism_ok"]) - int(t["mechanism_ok"]) for a, t in rows]
    return dict(
        n=len(rows),
        evidence=Counter(a["support"] for a in q),
        submitted_C=Counter(a["mechanisms"] for a in q),
        submitted_B6=Counter(a["mechanisms"] for a in b),
        c=rate(q, "mechanism_ok"),
        rule=rate(b, "mechanism_ok"),
        both=sum(a["mechanism_ok"] == t["mechanism_ok"] == "1" for a, t in rows),
        delta=paired(diff) if rows else None,
    )


def risk(x, y):
    # Independently draw groups, then re-select half in each arm, with the frozen ties.
    pairs = match(x, y)
    n = len(x)
    rng = np.random.default_rng(558842)

    def schedule(rows):
        order = sorted(
            range(n),
            key=lambda i: (
                not int(rows[i]["valid"]),
                -abs(float(rows[i]["p"] or 0.5) - 0.5),
                rows[i]["group"],
            ),
        )
        lost = [
            int(
                not int(r["valid"])
                or not int(r["sufficient"])
                or ("under" if float(r["p"] or 0.5) >= 0.5 else "over")
                != r["direction"]
            )
            for r in rows
        ]
        return np.asarray(order), np.array(lost)[order]

    def errors(mult, rank):
        order, loss = rank
        counts = mult[:, order].cumsum(axis=1).clip(max=n // 2)
        return np.diff(counts, axis=1, prepend=0) @ loss

    left, right = map(schedule, (x, y))
    samples = []
    for _ in range(50):
        cnt = rng.multinomial(n, np.full(n, 1 / n), size=200)
        samples.extend((errors(cnt, left) - errors(cnt, right)) / (n // 2))
    a, b = forced(x), forced(y)
    return dict(
        n=len(pairs),
        left=a,
        right=b,
        delta=(a[0] - b[0]) / (n // 2),
        ci95=np.quantile(samples, [0.025, 0.975]).tolist(),
    )


def diagnostic(source):
    models = list(table(source / "models.csv.gz"))
    by = defaultdict(dict)
    for r in models:
        by[r["panel"], r["plan"], r["arm"], r["variant"]][r["group"]] = r

    def arm(a, panel="sealed", plan=PRIMARY, variant=""):
        return by[panel, plan, a, variant]

    main = arm("Q-C")
    n = len(main)
    require(n == 1200, "main denominator")
    instrument = defaultdict(list)
    for r in table(source / "sealed-numeric.csv.gz"):
        if (
            r["plan"] == PRIMARY
            and r["kind"] == "single"
            and r["panel"] == "sealed"
            and r["arm"] == "B1"
        ):
            for attr in ("lsb", "resolution", "sigma"):
                instrument[attr + "=" + r[attr]].append(r)
        if (
            r["arm"] == "B6"
            and r["plan"] == PRIMARY
            and (r["group"] in main or r["panel"] in OOD)
        ):
            arm("B6", r["panel"])[r["group"]] = r

    def ordered(a, domain="sealed"):
        raw = arm(a, domain)
        return [raw[k] for k in sorted(raw)]

    pairs = match(ordered("Q-C"), ordered("B6"))
    splits = dict(
        main=pairs,
        observed_pair=[t for t in pairs if t[0]["support"] == PAIR],
        predicted_pair=[t for t in pairs if t[0]["mechanisms"] == PAIR],
        clear_power_shape=[
            t
            for t in pairs
            if t[0]["phase"] == "none"
            and t[0]["gold_shape"] == "True"
            and t[0]["gold_adequate"] == "no"
            and t[0]["evidence"] == "identified"
        ],
    )
    for e in EVIDENCE:
        splits[e] = [t for t in pairs if t[0]["evidence"] == e]
    for k in KINDS:
        splits["id_" + k] = [t for t in splits["identified"] if t[0]["kind"] == k]
    for d in OOD:
        splits[d] = match(ordered("Q-C", d), ordered("B6", d))
    splits["identified_submitted_pair"] = [
        t for t in splits["identified"] if t[0]["mechanisms"] == PAIR
    ]
    splits["identified_small_gap"] = [
        t for t in splits["identified"] if float(t[0]["bic_gap"]) < 10.0
    ]
    splits["identified_other_gap"] = [
        t for t in splits["identified"] if float(t[0]["bic_gap"]) >= 10.0
    ]
    keys = ("mechanisms", "branch", "shape", "adequate")
    variations = {}
    repeat = arm("Q-C", variant="repeat")
    for v in (
        "swap",
        "unit",
        "shift",
        "reverse",
        "wording",
        "noise",
        "rescan",
        "thinking",
    ):
        trial = arm("Q-C", variant=v)
        keep = sorted(
            k
            for k, r in trial.items()
            if r["valid"] == "1" and main[k]["valid"] == repeat[k]["valid"] == "1"
        )

        def changes(name, key):
            return [
                int(
                    any(
                        main[k][j] != arm("Q-C", variant=name)[k][j]
                        for j in (keys if key == "all" else [key])
                    )
                )
                for k in keep
            ]

        changes_by = {}
        for key in (*keys, "all"):
            a, b = changes(v, key), changes("repeat", key)
            changes_by[key] = dict(
                changed=count(sum(a), len(a)),
                repeat=count(sum(b), len(a)),
                excess=paired(np.subtract(a, b)) if a else None,
            )
        variations[v] = dict(
            paired=len(keep),
            old_ok=rate([main[k] for k in keep], "mechanism_ok"),
            new_ok=rate([trial[k] for k in keep], "mechanism_ok"),
            by_field=changes_by,
        )
    directions = {}
    strong = {}
    for a in [*NAMES, "B6"]:
        data = ordered(a)
        singles = sub(data, kind="single")
        directions[a] = dict(
            p_under=Counter(r["p"] for r in singles),
            direction=Counter(r["branch"] for r in singles),
            wrong_if_sufficient=sum(
                r["sufficient"] == "1" and r["direction_loss"] == "1" for r in singles
            ),
            by_phase={
                p: Counter(r["branch"] for r in singles if r["phase"] == p)
                for p in ("none", "unknown", "known", "shared")
            },
        )
        clear = sub(data, clear_correct_fit="1", evidence="identified")
        strong[a] = dict(
            identified_by_generator={
                k: rate(sub(data, evidence="identified", kind=k), "mechanism_ok")
                for k in KINDS
            },
            obvious=rate(clear, "mechanism_ok"),
            ambiguous_unique=rate(sub(data, evidence="ambiguous"), "mechanism_unique"),
            empty_insufficient=count(
                len(sub(data, evidence="insufficient", mechanisms="")),
                len(sub(data, evidence="insufficient")),
            ),
        )
    old = {}
    for plan in (BRIDGE, PRIMARY):
        q = list(arm("Qold", plan=plan).values())
        old[plan] = dict(
            eligible=Counter(r["adequate"] for r in q if r["eligible"] == "1"),
            overclaim=rate(sub(q, kind="single"), "covered"),
            alarms=rate(q, "alarm"),
        )
    risksets = {a: sub(ordered(a), kind="single") for a in ("Q-C", "Q-D", "B6")}
    return dict(
        scope="post hoc, no new hypotheses tested",
        false_valleys_numeric_single={
            k: rate(v, "shape_yes") for k, v in instrument.items()
        },
        bridge_direction={
            a + b: dict(
                n=len(rows), direction_miss=sum(r["covered"] == "1" for r in rows)
            )
            for a in ("0", "1")
            for b in ("0", "1")
            if (
                rows := [
                    r
                    for g, r in arm("Qold", plan=PRIMARY).items()
                    if r["kind"] == "single"
                    and arm("Qold", plan=BRIDGE)[g]["covered"] == a
                    and r["covered"] == b
                ]
            )
        },
        old=old,
        pairs={k: cross(v) for k, v in splits.items()},
        changes=variations,
        direction=directions,
        clear=strong,
        forced_50={a: risk(risksets[a], risksets["B6"]) for a in ("Q-C", "Q-D")},
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=RESULTS)
    p.add_argument("--out", type=Path, default=RESULTS)
    args = p.parse_args()
    data = diagnostic(args.input)
    report(args.out / "diagnostics.json", data)
    for domain, v in data["pairs"].items():
        print(domain, v["n"], v["c"]["k"], v["rule"]["k"], v["both"])
