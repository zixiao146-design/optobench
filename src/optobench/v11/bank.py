"""Group-first construction. Siblings differ only by measured readings and anonymous ID."""

import math
from math import pi
import random
from pathlib import Path
import secrets
from ..v1.common import read, write, lines, jsonl, digest, require, dumps
from .core import VERSION, REV, VARIANTS, PER_TYPE, TOL, WIDE
from .solver import response
from .judge import support, grade, reference_answer, truth
from .ledger import home

PUBLIC = {"demo": "optobench-v11-show", "dev": "optobench-v11-development"}


def rounded(v):
    return [round(x, 10) for x in v]


def identity(d, p, model="single"):
    a, b, *more = p
    extra = [abs(math.remainder(more[0], 2 * pi))] if d == "mzi" else [abs(v) for v in more]
    return digest([d, model if d == "ring" else "mzi", rounded(sorted((a, b)) + extra)])


def signatures(q, key):
    if q["task"] == "diagnose":
        return {identity(q["device"], p, m) for m, p in q["candidates"]}
    return {identity(q["device"], q["params"] if "params" in q else key["witness"])}


def params(d, r):
    if d == "ring":
        p = [r.uniform(0.915, 0.951), r.uniform(0.972, 0.99)]
    else:
        p = [r.uniform(0.52, 0.698), r.uniform(0.81, 0.964)]
    r.shuffle(p)
    if d == "mzi":
        p.append(r.uniform(-2.7, 2.7))
    return rounded(p)


def prediction(d, v, j, r, example):
    ch = "power" if v in ("through", "ports") else "field"
    port = 0 if d == "ring" else (j + int(ch == "field")) % 2
    p = params(d, r)
    base = [0.0, 0.06, -0.08] if d == "ring" else [0.0, pi / 2, pi]
    scale = 0.16 if d == "ring" else pi
    alt = [round(r.uniform(-0.95, -0.2) * scale, 7), round(r.uniform(0.11, 0.9) * scale, 7)]
    if example and d == "ring" and v == "through":
        p = [0.96, 0.98]
    if example and d == "mzi" and v == "field":
        p = [0.8, 0.6, 0.0]
        alt = [0.0, pi / 2]
    grid = "offset" if (j // 2 + int(ch == "field")) % 2 else "base"
    grids = dict(base=base, offset=alt)
    return dict(
        params=p,
        grids=grids,
        required=dict(port=port, channel=ch, grid=grid),
        length=len(grids[grid]) * (2 if ch == "field" else 1),
        tolerance=TOL,
    ), {}


def design(d, v, j, r, example):
    ring = d == "ring"
    process = v == "process"
    p = params(d, r)
    port = 0 if ring else j % 2
    if process and example:
        p = [0.985, 0.94] if ring else [0.65, 0.85, 0.0]
    x = [0.0, 0.066, 0.14] if ring else [0.0, pi / 2, pi, -pi / 2]
    width = 0.18 if ring else pi
    primary = rounded(response(d, p, "power", port, x))
    q = dict(
        port=port,
        x=x,
        target=primary,
        bounds=WIDE[d],
        region=[-width, width],
        length=len(p),
        tolerance=TOL,
    )
    if process:
        if ring:
            limits = [[0.88, 0.96], [0.96, 0.995]]
        else:
            limits = [[0.45, 0.75], [0.75, 1.0]]
        if p[0] > p[1]:
            limits.reverse()
        q["bounds"] = limits + ([] if ring else [[-pi, pi]])
        extra = [0.0, 0.025] if ring else [0.0, pi / 2]
        other = 0 if ring else 1 - port
        q["secondary"] = dict(
            x=extra, port=other, target=rounded(response(d, p, "field", other, extra))
        )
    h = [round(r.uniform(-width, width), 10) for _ in range(8)]
    return q, dict(hold=h, witness=p)


def pair(d, v, j, r, example):
    """Measure from the intersection of A/B error boxes or from a separated C box."""
    ring = d == "ring"
    for _ in range(250):
        bound = 0.004 if example else r.choice([0.004, 0.008, 0.016, 0.024])
        sym = j % 2 == 0 and v != "mechanism"
        p = params(d, r)
        port = 0 if ring or example else r.randrange(2)
        ch = "power"
        if v == "mechanism":
            x = [-0.14, -0.07, 0.0, 0.07, 0.14]
            g = round(r.uniform(0.002, 0.018), 8)
            candidates = [
                ["single", p],
                ["split", p + [g]],
                ["neighbor", p + [0.943, 0.981, r.choice([-1, 1]) * r.uniform(0.082, 0.13)]],
            ]
        else:
            if ring:
                x = [0.0, 0.07]
                third = rounded([r.uniform(0.932, 0.937), r.uniform(0.941, 0.946)])
                if example:
                    p = [0.92, 0.98]
                    third = [0.934, 0.945]
                if not sym:
                    ch = "field"
                    a = r.uniform(0.923, 0.975)
                    p = rounded([a, a + bound * (1 - a * a) * r.uniform(0.4, 0.75)])
                pp = p[::-1]
            elif v == "phase":
                if example:
                    p = [0.7, 0.9, pi / 3]
                x = [0.0, pi] if sym else [0.0, pi / 2, -pi / 2]
                if not sym:
                    p[2] = round(bound * r.uniform(0.9, 1.45) / (p[0] * p[1]), 9)
                pp = p[:2] + [-p[2]]
                third = p[:2] + [pi if example else r.uniform(2.65, pi)]
            else:
                x = [0.0, pi]
                if not sym:
                    ch = "field"
                    p[1] = round(p[0] + bound * r.uniform(0.85, 1.55), 9)
                    if p[1] >= 1:
                        continue
                pp = [p[1], p[0], p[2]]
                third = rounded([0.45, 0.48, p[2]])
            candidates = [["single" if ring else "mzi", z] for z in (p, pp, third)]
        y = [response(d, vec, ch, port, x, m) for m, vec in candidates]
        gap = max(abs(a - b) for a, b in zip(*y[:2]))
        if not sym and not 0.65 * bound <= gap <= 1.75 * bound:
            continue
        if not example:
            r.shuffle(candidates)
        shared = dict(
            device=d, channel=ch, port=port, x=x, candidates=candidates, bound=bound, length=3
        )

        def measure(a):
            return dict(
                shared,
                readings=rounded(
                    [z + (0 if example else r.uniform(-0.08, 0.08) * bound) for z in a]
                ),
            )

        a = measure([(u + w) / 2 for u, w in zip(*y[:2])])
        b = measure(y[2])
        ma, la = support(a)
        mb, lb = support(b)
        if la != ("equivalent" if sym else "insufficient") or lb != "unique":
            continue
        if sum(ma) != 2 or any(i and k for i, k in zip(ma, mb)):
            continue
        return [(a, {}), (b, {})]
    raise ValueError("pair construction failed " + v)


def generate(suite, secret):
    n = PER_TYPE[suite]
    seen = set()
    qs = []
    keys = {}
    for (d, t), variants in VARIANTS.items():
        for v in variants:
            paired = t == "diagnose"
            for j in range(n // (2 if paired else 1)):
                group = digest([REV, suite, secret, d, t, v, j])
                r = random.Random(group)
                args = (d, v, j, r, suite == "demo" and j == 0)
                items = (
                    pair(*args) if paired else [(prediction if t == "predict" else design)(*args)]
                )
                sig = signatures(dict(items[0][0], device=d, task=t), items[0][1])
                require(not sig & seen, "canonical duplicate")
                seen.update(sig)
                for public, key in items:
                    q = dict(public, protocol=VERSION, device=d, task=t, variant=v)
                    q["id"] = digest(["opaque", group, q])[:20]
                    require(q["id"] not in keys, "collision")
                    qs.append(q)
                    keys[q["id"]] = dict(
                        key,
                        group=group,
                        subset=j < (2 if suite == "test" else 1) * (1 if paired else 2),
                    )
    return sorted(qs, key=lambda q: q["id"]), keys, seen


def audit(qs, keys):
    from collections import Counter, defaultdict

    groups = defaultdict(list)
    layers = Counter()
    counts = Counter()
    by = set()
    for q in qs:
        k = keys[q["id"]]
        groups[k["group"]].append(q)
        counts[q["device"], q["task"], q["variant"]] += 1
        require(
            not set(q)
            & {
                "group",
                "subset",
                "witness",
                "hold",
                "level",
                "solution",
                "evidence",
                "seed",
                "answer",
            },
            "private fields",
        )
        if q["task"] == "design":
            h = k["hold"]
            require(
                len(set(h)) == 8
                and not set(h) & set(q["x"] + q.get("secondary", {}).get("x", []))
                and all(q["region"][0] <= z <= q["region"][1] for z in h),
                "held coordinates",
            )
        if q["task"] == "diagnose":
            layers[support(q)[1]] += 1
        require(grade(q, k, reference_answer(q, k))["success"], "invalid witness")
    for members in groups.values():
        key = keys[members[0]["id"]]
        sig = signatures(members[0], key)
        require(not sig & by, "mother overlap")
        by.update(sig)
        if members[0]["task"] != "diagnose":
            require(len(members) == 1, "unexpected sibling")
            continue
        require(len(members) == 2, "split pair")
        a, b = members

        def without(q):
            return {k: v for k, v in q.items() if k not in ("id", "readings")}

        require(without(a) == without(b) and support(a)[0] != support(b)[0], "pair leakage")
        require(key["subset"] == keys[b["id"]]["subset"], "subset split pair")
        for item in members:
            mask, _ = support(item)
            for bit, (m, p) in zip(mask, item["candidates"]):
                if bit:
                    z = truth(item["device"], p, item["channel"], item["port"], item["x"], m)
                    require(
                        max(abs(i - j) for i, j in zip(z, item["readings"])) <= item["bound"],
                        "unphysical observation",
                    )
    require(len(counts) == 12 and len(set(counts.values())) == 1, "strata")
    return dict(
        n=len(qs),
        mothers=len(groups),
        pairs=sum(len(x) == 2 for x in groups.values()),
        layers=dict(layers),
        inputs=digest(qs),
        binding=digest(keys),
        canonical=digest(sorted(by)),
        subset=digest([q["id"] for q in qs if keys[q["id"]]["subset"]]),
    )


def load(suite):
    if suite in PUBLIC:
        return generate(suite, PUBLIC[suite])[:2]
    require(suite == "test", "suite")
    folder = home() / "bank"
    require(
        all((folder / x).is_file() for x in ("test.jsonl", "private.json")),
        "缺少私有原题 bank/test.jsonl 或裁判绑定 bank/private.json",
    )
    qs = lines(folder / "test.jsonl")
    keys = read(folder / "private.json")
    binding = read(Path(__file__).with_name("binding.json"))
    require(
        digest(qs) == binding["inputs"] and digest(keys) == binding["binding"],
        "test binding changed",
    )
    return qs, keys


def construct(out, seal=False, verify=False):
    folder = home() / "bank"
    seeds = dict(PUBLIC)
    if seal:
        p = folder / "seed"
        if not p.exists():
            require(not verify and not (out / "freeze.json").exists(), "缺少私有原键 bank/seed")
            write(p, secrets.token_hex(32), once=True)
        seeds["test"] = p.read_text()
    used = set()
    stats = {}
    for suite, seed in seeds.items():
        qs, ks, sign = generate(suite, seed)
        require(not sign & used, "cross-split reuse")
        used.update(sign)
        stats[suite] = audit(qs, ks)
        target = (folder if suite == "test" else out) / (suite + ".jsonl")

        def bind(p, v):
            if p.exists() or verify:
                require(
                    p.read_text() == (v if type(v) is str else dumps(v) + "\n"),
                    "file mismatch " + str(p),
                )
            else:
                write(p, v, once=True)

        bind(target, jsonl(qs))
        if suite == "test":
            bind(folder / "private.json", ks)
            bind(out / "test-index.json", sorted(digest(q) for q in qs))
            bind(out / "splits.json", dict(generator=REV, seed=digest(seed), sets=stats))
            bind(
                Path("src/optobench/v11/binding.json"),
                {k: stats["test"][k] for k in ("inputs", "binding")},
            )
    return stats
