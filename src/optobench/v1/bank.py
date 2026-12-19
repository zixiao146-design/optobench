"""Independent scenes. The device seed and design validation never enter an offer."""

import math
import os
from pathlib import Path
import random
import secrets

from .common import CELLS, COUNTS, VERSION, VARIANTS, TOL, digest, jsonl, lines, read, require, write
from .judge import compatible, reference
from .physics import forward

REV = "scene-1"
PUBLIC_SEEDS = {"dev": "optobench.v1.dev.291723", "demo": "optobench.v1.demo.8831"}
LIMITS = {"ring": [[0.88, 0.995], [0.88, 0.995]], "mzi": [[0.45, 1], [0.45, 1], [-math.pi, math.pi]]}


def params(d, r):
    if d == "ring":
        p = [round(r.uniform(0.907, 0.953), 6), round(r.uniform(0.969, 0.989), 6)]
    else:
        p = [round(r.uniform(0.51, 0.73), 6), round(r.uniform(0.79, 0.97), 6)]
    r.shuffle(p)
    if d == "mzi":
        p.append(round(r.uniform(0.36, 1.43) * r.choice([-1, 1]), 6))
    return p


def diagnosis(d, v, level, r):
    for _ in range(250):
        p = params(d, r)
        x = [0.0]
        if v == "mechanism":
            a, t = p
            c = [
                ["single", p],
                ["split", [a, t, round(r.uniform(0.036, 0.094), 6)]],
                [
                    "neighbor",
                    [a, t, 0.943, 0.981, round(r.choice([-1, 1]) * r.uniform(0.07, 0.145), 6)],
                ],
            ]
            channel = "power"
            x = [-0.14, -0.07, 0.0, 0.07, 0.14]
        elif v == "branch":
            c = [
                ["single", p],
                ["single", p[::-1]],
                ["single", [round(r.uniform(0.930, 0.937), 6), round(r.uniform(0.939, 0.947), 6)]],
            ]
            channel = "power" if level == "equivalent" else "complex"
            x = [0.0, 0.07]
        elif v == "phase":
            u, w, b = p
            c = [["mzi", p], ["mzi", [u, w, -b]], ["mzi", [u, w, 2.86]]]
            channel = "power"
            x = [0.0, math.pi] if level == "equivalent" else [0.0, math.pi / 2, -math.pi / 2]
        else:
            u, w, b = p
            c = [["mzi", p], ["mzi", [w, u, b]], ["mzi", [0.55, 0.55, b]]]
            channel = "power" if level == "equivalent" else "complex"
            x = [0.0, math.pi]
        r.shuffle(c)
        mode, truth = r.choice(c)
        tol = (
            0.004
            if level != "insufficient"
            else {"mechanism": 0.31, "phase": 0.39, "branch": 0.43, "imbalance": 0.18}[v]
        )
        obs = [round(y + r.uniform(-0.48, 0.48) * tol, 8) for y in forward(d, truth, channel, x, mode)]
        public = dict(
            device=d, x=x, candidates=c, readings=obs, channel=channel, bound=tol, length=len(c)
        )
        support, derived = compatible(public)
        if derived == level and sum(support) <= 2:
            require(support[c.index([mode, truth])], "generating hypothesis lost")
            return public, [mode, truth]
    raise ValueError("no admissible diagnostic scene")


def sample(device, task, variant, index, seed):
    r = random.Random(digest([REV, seed, device, task, variant, index]))
    q = dict(protocol=VERSION, device=device, task=task, variant=variant)
    judge = {}
    if task == "diagnose":
        levels = (
            ("unique", "insufficient")
            if variant == "mechanism"
            else ("unique", "equivalent", "insufficient", "equivalent")
        )
        spec, scene = diagnosis(
            device,
            variant,
            levels[
                (1 if seed == PUBLIC_SEEDS["demo"] and variant in ("branch", "mechanism") else index)
                % len(levels)
            ],
            r,
        )
        q.update(spec)
    else:
        p = params(device, r)
        scene = ["single" if device == "ring" else "mzi", p]
        ch = (
            "complex"
            if variant in ("field", "complex_target")
            else "ports"
            if variant == "ports"
            else "power"
        )
        q.update(channel=ch, tolerance=TOL)
        if task == "predict":
            span = 0.16 if device == "ring" else math.pi
            xs = [0.0, round(r.uniform(0.12, 0.95) * span * r.choice([-1, 1]), 6)]
            if ch == "power":
                xs.append(round(-0.6 * xs[1], 6))
            q.update(x=xs, params=p, length=len(xs) * (1 if ch == "power" else 2))
        else:
            if device == "ring":
                xs = [0.0, 0.066] if ch == "complex" else [0.0, 0.066, 0.14]
                held = [round(r.choice([-1, 1]) * r.uniform(0.005, 0.175), 8) for _ in range(8)]
            else:
                xs = [0.0, math.pi] if ch == "complex" else [0.0, math.pi / 2, math.pi, -math.pi / 2]
                held = [round(r.uniform(-math.pi, math.pi), 8) for _ in range(8)]
            require(len(set(held)) == 8 and not set(held) & set(xs), "validation collision")
            q.update(
                x=xs,
                bounds=LIMITS[device],
                length=len(p),
                target=[round(y, 9) for y in forward(device, p, ch, xs)],
            )
            judge.update(points=held, design=p)
            require(
                max(abs(a - b) for a, b in zip(q["target"], reference(device, p, ch, xs), strict=True))
                < 1e-8,
                "design reference",
            )

    # Canonical group key ignores order of interchangeable arms and signs.
    def identity(m, p):
        return digest([device, m, sorted(p[:2]), *[abs(z) for z in p[2:]]])

    keys = {identity(m, p) for m, p in q.get("candidates", [scene])}
    q["id"] = digest(["anonymous", q])[:20]
    return q, judge, keys


def generate(suite, seed):
    groups = {}
    keys = set()
    for d, t in CELLS:
        for v in VARIANTS[d, t]:
            for i in range(COUNTS[suite] // 2):
                q, j, k = sample(d, t, v, i, seed)
                require(not keys & k and q["id"] not in groups, "correlated scenes")
                keys.update(k)
                groups[q["id"]] = (q, j)
    ordered = [groups[k] for k in sorted(groups)]
    return [x[0] for x in ordered], {q["id"]: j for q, j in ordered}, keys


def root():
    return Path(os.environ.get("OPTOBENCH_V1_BANK", ".optobench-private/v1/bank"))


def seal(folder):
    """One-shot private seed, commitment to every unseen case and disjoint splits."""
    folder = Path(folder)
    state = root()
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    seedfile = state / "seed"
    if not seedfile.exists():
        write(seedfile, secrets.token_hex(32), once=True)
    seed = seedfile.read_text()
    keys = set()
    manifest = {}
    for suite, value in [*PUBLIC_SEEDS.items(), ("v1-test", seed)]:
        qs, judge, k = generate(suite, value)
        require(not keys & k, "cross-split reuse")
        keys.update(k)
        manifest[suite] = dict(
            n=len(qs), groups=digest(sorted(k)), inputs=digest(qs), binding=digest(judge)
        )
        dest = state if suite == "v1-test" else folder
        write(dest / (suite + ".jsonl"), jsonl(qs), once=True)
        if suite == "v1-test":
            write(state / "validation.json", judge, once=True)
            write(folder / "test-index.json", sorted(digest(q) for q in qs), once=True)
    write(
        folder / "splits.json",
        dict(generator=REV, seed_commitment=digest(seed), splits=manifest),
        once=True,
    )


def load(suite):
    if suite in PUBLIC_SEEDS:
        return generate(suite, PUBLIC_SEEDS[suite])[:2]
    require(suite == "v1-test", "suite")
    state = root()
    require(
        (state / "v1-test.jsonl").is_file(),
        "v1-test 需要只读裁判目录 OPTOBENCH_V1_BANK，公开可运行 dev 或 demo",
    )
    qs = lines(state / "v1-test.jsonl")
    bindings = read(state / "validation.json")
    spec = read(Path(__file__).with_name("binding.json"))
    require(digest(qs) == spec["inputs"] and digest(bindings) == spec["binding"], "test binding")
    return qs, bindings
