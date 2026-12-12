"""只依赖两张数值表、正式响应与评分表。"""

from collections import Counter
from itertools import product

from .archive import ARMS
from .core import DOMAINS, LEGACY, PRIMARY, SETS, check, holm, pair, rate, table

TARGET = "neighbor|split"


def category(r):
    if r["arm"] in LEGACY:
        return "无字段"
    if r["valid"] != "1":
        return "非法"
    return r["mechanisms"] or "空集"


def tiers(data):
    yield "全部", data
    for name in ("identified", "ambiguous", "insufficient"):
        yield name, [r for r in data if r["evidence"] == name]


def describe(archive, out):
    main = archive.main
    by = {a: [archive.decisions[g][a] for g in main] for a in ARMS}
    y = by["B6"]
    supports = [r["support"] for r in y]
    fixed = min(SETS, key=lambda k: (-archive.dev[k], k))
    freq = []

    def frequency(panel, name, counts, na=None):
        n = sum(counts.values())
        freq.append(
            dict(
                panel=panel,
                arm=name,
                n=n,
                **{k: counts[k] for k in SETS},
                empty=counts["空集"],
                set_abstain=counts["空集"],
                invalid=counts["非法"],
                unavailable=counts["无字段"],
                branch_na=na,
            )
        )

    frequency("开发", "裁判", archive.dev)
    frequency("主组", "裁判", Counter(supports))
    levels = []
    pairs = []
    for name, rr in by.items():
        frequency("主组", name, Counter(map(category, rr)), sum(r["branch"] == "na" for r in rr))
        if name in LEGACY:
            continue
        for t, rs in tiers(rr):
            exact = sum(category(r) == r["support"] for r in rs)
            original = sum(int(r["mechanism_ok"]) for r in rs)
            levels.append(
                dict(
                    arm=name,
                    tier=t,
                    n=len(rs),
                    exact=exact,
                    rate=rate(exact, len(rs)),
                    r3=original,
                    r3_rate=rate(original, len(rs)),
                    invalid=sum(r["valid"] == "0" for r in rs),
                    empty=sum(category(r) == "空集" for r in rs),
                )
            )
    for domain in DOMAINS:
        ids = [g for g, (p, _) in archive.ids.items() if p == domain]
        frequency(domain, "裁判", Counter(archive.numeric[g, PRIMARY]["support"] for g in ids))
        for a in ("Q-C", "B6"):
            rr = [
                archive.models[g, PRIMARY, a, ""] if a == "Q-C" else archive.numeric[g, PRIMARY]
                for g in ids
            ]
            frequency(
                domain,
                a,
                Counter(r["mechanisms"] or ("非法" if r.get("valid") == "0" else "空集") for r in rr),
            )
            pairs.append(
                dict(
                    panel=domain,
                    arm=a,
                    n=len(ids),
                    exact=sum(int(r["set_exact"]) for r in rr),
                    r3=sum(int(r["mechanism_ok"]) for r in rr),
                )
            )
    table(out, "frequency", freq)
    table(out, "tiers", levels)
    table(out, "pressure", pairs)
    constants = []
    for field in ("set_exact", "mechanism_ok"):
        group = []
        for z in SETS:
            m = [int(r[field]) for r in by["Q-C"]]
            k = [int(x == z) for x in supports]
            group.append(
                dict(
                    metric=field,
                    constant=z,
                    dev_n=sum(archive.dev.values()),
                    dev_count=archive.dev[z],
                    dev_choice=int(z == fixed),
                    hits=sum(k),
                    rate=rate(sum(k), len(k)),
                    C_hits=sum(m),
                    **pair(m, k),
                )
            )
        holm(group)
        constants += group
    table(out, "constants", constants)
    table(
        out,
        "constant_tiers",
        (
            dict(
                tier=t,
                constant=z,
                n=len(rs),
                hit=sum(r["support"] == z for r in rs),
                dev_choice=int(z == fixed),
            )
            for t, rs in tiers(y)
            for z in SETS
        ),
    )
    extra = []
    for flag in ("全部", "1", "0"):
        subset = [
            r for r in by["Q-C"] if r["kind"] == "single" and (flag == "全部" or flag == r["sufficient"])
        ]
        for a in ("both", "under", "over"):
            extra.append(
                dict(
                    sufficient=flag,
                    constant=a,
                    **pair(
                        [int(r["branch_ok"]) for r in subset],
                        [a == (r["direction"] if int(r["sufficient"]) else "both") for r in subset],
                    ),
                )
            )
    table(out, "direction_pairs", extra)
    table(
        out,
        "matched",
        (
            dict(
                group=g,
                n=1,
                truth=r["support"],
                evidence=r["evidence"],
                **{a: category(by[a][i]) for a in ("Q-C", "Q-E", "Q-D", "B6")},
                C_only_vs_split=int(by["Q-C"][i]["set_exact"] == "1" and r["support"] != "split"),
                split_only_vs_C=int(by["Q-C"][i]["set_exact"] == "0" and r["support"] == "split"),
            )
            for i, (g, r) in enumerate(zip(main, y))
        ),
    )
    morphology(out, by)
    directions(out, by)
    multiple(out, by)
    stability(out, archive)
    return fixed


def morphology(out, by):
    cross = []
    overview = []
    for a in ("Qold", "B2", "Q-C", "B6"):
        for panel, subset in (
            ("配准背散射", [r for r in by[a] if r["eligible"] == "1"]),
            ("真单模", [r for r in by[a] if r["kind"] == "single"]),
        ):
            n = len(subset)
            check(all(r["kind"] == ("single" if panel == "真单模" else "split") for r in subset), panel)
            for v, h, e in product((0, 1), (0, 1), ([None] if a in LEGACY else (0, 1))):
                rr = [
                    r
                    for r in subset
                    if (int(r["visible"]), int(r["alarm"]), r["set_exact"])
                    == (v, h, "" if e is None else str(e))
                ]
                cross.append(dict(panel=panel, arm=a, n=n, visible=v, alarm=h, exact=e, count=len(rr)))
            for v in ("全部", "0", "1"):
                rr = [r for r in subset if v == "全部" or r["visible"] == v]
                if not rr:
                    continue

                def scored(f):
                    return None if a in LEGACY else sum(f(r) for r in rr)

                overview.append(
                    dict(
                        panel=panel,
                        arm=a,
                        visible=v,
                        n=len(rr),
                        morphology_yes=sum(r["gold_shape"] == "True" for r in rr),
                        shape_yes=scored(lambda r: r["shape"] == "True"),
                        shape_correct=scored(lambda r: r["shape"] == r["gold_shape"]),
                        alarm=sum(int(r["alarm"]) for r in rr),
                        includes_truth=scored(lambda r: r["kind"] in r["mechanisms"].split("|")),
                        truth_alone=scored(lambda r: r["mechanisms"] == r["kind"]),
                        exact=scored(lambda r: category(r) == r["support"]),
                        r3=scored(lambda r: int(r["mechanism_ok"])),
                    )
                )
    table(out, "registration", overview)
    table(out, "registration_cross", cross)


def directions(out, by):
    result = []
    for a in (*by, "固定both", "固定under", "固定over"):
        rr = [r for r in by.get(a, by["B6"]) if r["kind"] == "single"]
        for s, phase in product(("全部", "1", "0"), ("全部", "none", "known", "shared", "unknown")):
            filtered = [
                r
                for r in rr
                if (phase == "全部" or phase == r["phase"]) and (s == "全部" or r["sufficient"] == s)
            ]
            if not filtered:
                continue
            freq = Counter()
            hit = forced = 0
            for r in filtered:
                branch = a[2:] if a.startswith("固定") else r["branch"] or "invalid"
                freq[branch] += 1
                hit += branch == (r["direction"] if int(r["sufficient"]) else "both")
                forced += branch in ("under", "over") and r["sufficient"] == "0"
            result.append(
                dict(
                    arm=a,
                    power_only=int(a in LEGACY),
                    sufficient=s,
                    phase=phase,
                    n=len(filtered),
                    hit=hit,
                    rate=rate(hit, len(filtered)),
                    unsupported=forced,
                    **{k: freq[k] for k in ("under", "over", "both", "na", "invalid")},
                )
            )
    table(out, "direction", result)


def multiple(out, by):
    comparisons = []
    error = []
    for name, select in (
        ("全部", lambda r: True),
        ("唯一", lambda r: r["evidence"] == "identified"),
        ("多解释", lambda r: r["evidence"] != "identified"),
    ):
        cohorts = {a: [r for r in by[a] if select(r)] for a in ("Q-C", "B6")}
        for key in ("set_exact", "mechanism_ok"):
            comparisons.append(
                dict(
                    tier=name,
                    metric=key,
                    **pair(*[[int(r[key]) for r in rr] for rr in cohorts.values()]),
                )
            )
        for a, rr in cohorts.items():
            c = Counter()
            for r in rr:
                y = set(r["support"].split("|"))
                z = set(filter(None, r["mechanisms"].split("|")))
                if r["valid"] == "0":
                    c["invalid"] += 1
                    continue
                label = (
                    "exact"
                    if y == z
                    else "size_only"
                    if len(y) == len(z)
                    else "larger"
                    if len(z) > len(y)
                    else "smaller"
                )
                c[label] += 1
                c["missing"] += bool(y - z)
                c["extra"] += bool(z - y)
                c["superset"] += y < z
                c["subset"] += z < y
                c["empty"] += not z
                c["truth2"] += r["support"] == TARGET
                c["answer2"] += r["mechanisms"] == TARGET
                c["hit2"] += r["support"] == r["mechanisms"] == TARGET
                c["truth3"] += len(y) == 3
                c["answer3"] += len(z) == 3
                c["contains_hit"] += set(TARGET.split("|")) <= z and y == z
            check(
                sum(c[k] for k in ("exact", "size_only", "larger", "smaller", "invalid")) == len(rr),
                "多解分类",
            )
            error.append(
                dict(
                    tier=name,
                    arm=a,
                    n=len(rr),
                    **{
                        k: c[k]
                        for k in "exact size_only larger smaller invalid missing extra superset subset empty truth2 answer2 hit2 truth3 answer3 contains_hit".split()
                    },
                    precision2=rate(c["hit2"], c["answer2"]),
                    recall2=rate(c["hit2"], c["truth2"]),
                )
            )
    table(out, "C_B6", comparisons)
    table(out, "multiple", error)


def stability(out, archive):
    keys = ("mechanisms", "shape", "adequate", "branch")
    groups = archive.main[:80]
    b = {v: [archive.models[g, PRIMARY, "Q-C", v] for g in groups] for v in ("", "repeat", "swap")}
    changes = []
    for v in ("repeat", "swap"):
        for x, y in zip(b[""], b[v]):
            check(x["input_hash"] == y["input_hash"] and x["valid"] == y["valid"] == "1", v)
            check((x["request_hash"] == y["request_hash"]) == (v == "repeat"), "复问请求")
    for metric in (*keys, "four", "set_exact", "mechanism_ok", "p"):

        def diff(x, y):
            if metric == "four":
                return any(x[k] != y[k] for k in keys)
            return x[metric] != y[metric]

        flags = {v: [diff(x, y) for x, y in zip(b[""], b[v])] for v in ("swap", "repeat")}
        changes.append(
            dict(
                metric=metric,
                swap=sum(flags["swap"]),
                repeat=sum(flags["repeat"]),
                **pair(flags["swap"], flags["repeat"]),
            )
        )
    table(out, "stability", changes)
    table(
        out,
        "correctness",
        (
            dict(
                metric=k, left=x, right=y or "原版", **pair(*[[int(r[k]) for r in b[v]] for v in (x, y)])
            )
            for k in ("set_exact", "mechanism_ok")
            for x, y in (("repeat", ""), ("swap", ""), ("swap", "repeat"))
        ),
    )
