"""Statistics at the actual unit of observation, and a metadata-only diagnostic audit."""

from collections import Counter, defaultdict
from itertools import combinations
import random
from ..v1.common import dumps, require
from .core import VARIANTS
from .solver import response
from .judge import support

BOOT = 10000
SEED = 110319
TOOLS = ("B0", "B1", "qwen", "gemma", "llama")
MODELS = TOOLS[2:]
COUNTS = (
    "valid",
    "success",
    "actions",
    "legal",
    "errors",
    "config_error",
    "execution_error",
    "offered",
    "interpretation",
    "physical",
    "unsupported",
    "missed",
    "added",
    "abstain",
    "feasible",
    "public_pass",
    "calls",
    "prompt",
    "output",
    "evaluations",
    "actual_evaluations",
    "analytic",
    "iterations",
    "seconds",
    "tool_seconds",
)


def summarize(rows):
    n = len(rows)
    stats = dict(n=n)
    for k in COUNTS:
        stats[k] = round(sum(r[k] or 0 for r in rows), 8)
    for k in ("rmse", "held"):
        values = [r[k] for r in rows if r[k] is not None]
        stats[k + "_n"] = len(values)
        stats[k] = sum(values) / len(values) if values else None
    stats.update(
        rate=stats["success"] / n,
        valid_rate=stats["valid"] / n,
        legal_rate=stats["legal"] / stats["actions"] if stats["actions"] else None,
        nonunique=sum(r["level"] in ("equivalent", "insufficient") for r in rows),
        design_n=sum(r["task"] == "design" for r in rows),
        failures=dumps(dict(Counter(r["reason"] for r in rows if not r["success"]))),
    )
    return stats


def table(rows, fields):
    grouped = defaultdict(list)
    for r in rows:
        grouped[tuple(r[f] for f in fields)].append(r)
    return [dict(zip(fields, k), **summarize(v)) for k, v in sorted(grouped.items())]


def blind(visible, with_candidates):
    # Estimate the possible degeneracy from the instrument or overlapping boxes, without measurements.
    if not with_candidates:
        level = (
            "equivalent" if visible["channel"] == "power" and len(visible["x"]) == 2 else "unique"
        )
        return level, [1, 1, 0] if level == "equivalent" else [1, 0, 0]
    ys = [
        response(visible["device"], p, visible["channel"], visible["port"], visible["x"], m)
        for m, p in visible["candidates"]
    ]
    dist, i, j = min(
        (max(abs(a - b) for a, b in zip(ys[i], ys[j])), i, j) for i, j in combinations(range(3), 2)
    )
    if dist > 2 * visible["bound"]:
        return "unique", [1, 0, 0]
    return ("equivalent" if dist <= 1e-9 else "insufficient"), [int(k in (i, j)) for k in range(3)]


def controls(qs, keys):
    rows = []
    for d in ("ring", "mzi", "all"):
        select = [q for q in qs if q["task"] == "diagnose" and d in ("all", q["device"])]
        for access in (False, True):
            same = {}
            levels = masks = 0
            for q in select:
                view = {k: q[k] for k in ("device", "variant", "channel", "port", "x", "bound")}
                if access:
                    view["candidates"] = q["candidates"]
                pred = blind(view, access)
                group = keys[q["id"]]["group"]
                require(same.setdefault(group, pred) == pred, "sibling leakage")
                actual, level = support(q)
                levels += pred[0] == level
                masks += pred[1] == actual
            require(max(levels, masks) <= len(same), "metadata leak")
            rows.append(
                dict(
                    device=d,
                    reader="metadata+candidates" if access else "metadata",
                    n=len(select),
                    parents=len(same),
                    level_hits=levels,
                    set_hits=masks,
                )
            )
    return rows


def histogram(rows, keys, subset=False):
    """No row or pair identity is released. Counts preserve joint bootstrap vectors."""
    labels = [("tools", n) for n in (MODELS if subset else TOOLS)]
    if subset:
        labels += [("direct", n) for n in MODELS]
    groups = defaultdict(Counter)
    for r in rows:
        k = keys[r["id"]]
        label = (r["track"], r["participant"])
        if label not in labels or (subset and not k["subset"]):
            continue
        g = groups[r["device"], r["task"], r["variant"], k["group"]]
        g[label] += r["success"]
        g["n"] += 1
    dist = Counter()
    for (d, t, v, _), g in groups.items():
        size = 2 if t == "diagnose" else 1
        require(g["n"] == len(labels) * size, "incomplete paired group")
        dist[d, t, v, size, tuple(g[n] for n in labels)] += 1
    return [
        dict(device=d, task=t, variant=v, size=size, hits=list(vec), multiplicity=count)
        for (d, t, v, size, vec), count in sorted(dist.items())
    ]


def cluster(hist, subset=False):
    """Percentile bootstrap. One shared index draw per mother, fixed size per stratum."""
    names = list(TOOLS) if not subset else list(MODELS) + [x + "-direct" for x in MODELS]
    m = len(names)
    comps = [(i, None) for i in range(m)]
    comps += [(i, i + 3) for i in range(3)] if subset else list(combinations(range(m), 2))
    rng = random.Random(SEED + int(subset))
    groups = defaultdict(list)
    for r in hist:
        groups[r["device"], r["task"], r["variant"]].extend([r["hits"]] * r["multiplicity"])
    require(len(groups) == 12, "stratum count")
    samples = {}
    for (d, t), variants in VARIANTS.items():
        pools = [groups[d, t, v] for v in variants]
        n = 8 if subset else 64
        require(all(len(p) == n // (4 if t == "diagnose" else 2) for p in pools), "maternal strata")
        point = [sum(a) for a in zip(*(pools[0] + pools[1]))]
        draws = []
        for _ in range(BOOT):
            v = rng.choices(pools[0], k=len(pools[0])) + rng.choices(pools[1], k=len(pools[1]))
            draws.append(tuple(map(sum, zip(*v))))
        samples[d, t] = (n, sum(map(len, pools)), point, draws)
    overall = [sum(p) for p in zip(*(c[2] for c in samples.values()))]
    boot = [tuple(map(sum, zip(*v))) for v in zip(*(c[3] for c in samples.values()))]
    samples["all", "all"] = (
        sum(v[0] for v in samples.values()),
        sum(v[1] for v in samples.values()),
        overall,
        boot,
    )
    result = []
    for (d, t), (n, mothers, point, draws) in samples.items():
        for i, j in comps:

            def diff(values):
                return values[i] - (0 if j is None else values[j])

            values = sorted(diff(u) for u in draws)
            result.append(
                dict(
                    device=d,
                    task=t,
                    left=names[i],
                    right=names[j] if j is not None else "",
                    n=n,
                    parents=mothers,
                    hits_or_difference=diff(point),
                    estimate=diff(point) / n,
                    lower=values[249] / n,
                    upper=values[9749] / n,
                )
            )
    return result


def paired(rows, keys):
    out = []
    for m in MODELS:
        a, b = (
            {
                r["id"]: r["success"]
                for r in rows
                if r["participant"] == m and r["track"] == t and keys[r["id"]]["subset"]
            }
            for t in ("direct", "tools")
        )
        require(a.keys() == b.keys() and len(a) == 48, "direct alignment")
        x = Counter((a[k], b[k]) for k in a)
        out.append(
            dict(
                model=m,
                n=len(a),
                parents=len({keys[k]["group"] for k in a}),
                both=x[1, 1],
                tools_only=x[0, 1],
                direct_only=x[1, 0],
                neither=x[0, 0],
            )
        )
    return out
