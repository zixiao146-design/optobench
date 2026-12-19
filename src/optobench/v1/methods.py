"""Public analytical inversions, bounded tools and predeclared references."""

import cmath
from functools import lru_cache
import math
import statistics

from ..microring.fitting import coefficients
from .common import numbers, operations, require
from .physics import evaluate, residuals, rms


def invert(q):
    """Use only anchor readings. No validation points or starting oracle."""
    y = q["target"]
    coherent = q["channel"] == "complex"
    if q["device"] == "ring":
        h0 = y[0]
        p0, px = (h0 * h0, y[2] ** 2 + y[3] ** 2) if coherent else y[:2]
        depth = 1 - p0
        b = (depth / (1 - px) - 1) / (4 * math.sin(q["x"][1] / 2) ** 2)
        # b = at / (1-at)^2. Stable smaller root; infer order only with field sign.
        product = 2 * b / (2 * b + 1 + math.sqrt(4 * b + 1))
        low, high = coefficients(product, depth)
        return [high, low] if coherent and h0 < 0 else [low, high]
    if coherent:
        z0, zpi = complex(*y[:2]), complex(*y[2:])
        u = (z0 + zpi).real
        b = zpi - z0
        return [u, abs(b), cmath.phase(b)]
    b = complex(y[0] - y[2], y[3] - y[1])
    avg = sum(y) / 4
    total = math.sqrt(4 * avg + 2 * abs(b))
    diff = math.sqrt(max(0, 4 * avg - 2 * abs(b)))
    return [(total + diff) / 2, (total - diff) / 2, cmath.phase(b)]


def count(q):
    return len(q["x"])


def tool(q, msg):
    require(
        isinstance(msg, dict) and set(msg) == {"op", "values"} and msg["op"] in operations(q),
        "tool or keys",
    )
    op, args = msg["op"], msg["values"]
    if op == "check":
        require(numbers(args, q["length"]), "tool dimension")
        require(
            all(lo <= v <= hi for v, (lo, hi) in zip(args, q["bounds"], strict=True)), "tool bounds"
        )
        y = evaluate(q, args)
        return {"anchor_rmse": rms(y, q["target"]), "computed": y}, count(q)
    require(args == [], "no arguments")
    if op == "solve":
        return {"computed": evaluate(q, q["params"])}, count(q)
    if q["task"] == "diagnose":
        return {"max_error_in_bounds": residuals(q)}, count(q) * len(q["candidates"])
    return {"parameters": invert(q)}, 0


def numerical(q):
    op = "solve" if q["task"] == "predict" else "fit"
    value, n = tool(q, {"op": op, "values": []})
    if q["task"] == "predict":
        v = value["computed"]
    elif q["task"] == "diagnose":
        v = [int(x <= 1 + 1e-10) for x in value["max_error_in_bounds"]]
    else:
        v = value["parameters"]
    return v, n


@lru_cache(maxsize=1)
def development_prior():
    from .bank import generate, PUBLIC_SEEDS

    qs = generate("dev", PUBLIC_SEEDS["dev"])[0]
    prior = {}
    for q in qs:
        if q["task"] == "diagnose":
            continue
        k = q["device"], q["task"], q["variant"]
        prior.setdefault(k, []).append(numerical(q)[0])
    # A small fixed menu (quartile representatives by first parameter).
    for k, data in prior.items():
        if k[1] == "design":
            prior[k] = sorted(data)[2::4]
        else:
            prior[k] = list(map(statistics.median, zip(*data)))
    return prior


def simple(q):
    if q["task"] == "diagnose":
        distance = residuals(q)
        i = distance.index(min(distance))
        return [int(j == i) for j in range(len(distance))], len(distance) * count(q)
    ref = development_prior()[q["device"], q["task"], q["variant"]]
    if q["task"] == "predict":
        return ref, 0
    return min(ref, key=lambda p: rms(q["target"], evaluate(q, p))), len(ref) * count(q)


def baseline(q, name):
    v, n = {"simple": simple, "numerical": numerical}[name](q)
    return {"op": "final", "values": v}, n
