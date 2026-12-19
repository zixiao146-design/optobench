"""Private scoring. Independent real-component reference, no solver calls."""

import math
from ..v1.judge import reference, error
from ..v1.common import numbers, require
from .core import inside, TOL


def truth(d, p, ch, port, x, mode="single"):
    if d == "ring":
        require(port == 0, "reference port")
        return reference(d, p, "complex" if ch == "field" else ch, x, mode)
    u, v, b = p
    sign = 1 - 2 * port
    out = []
    for a in x:
        c = math.cos(a + b)
        if ch == "field":
            out.extend([(u + sign * v * c) / 2, sign * v * math.sin(a + b) / 2])
        else:
            out.append((u * u + v * v + sign * 2 * u * v * c) / 4)
    return out


def support(q):
    ys = [truth(q["device"], p, q["channel"], q["port"], q["x"], m) for m, p in q["candidates"]]
    mask = [
        int(all(abs(v - z) <= q["bound"] + 1e-10 for v, z in zip(row, q["readings"], strict=True)))
        for row in ys
    ]
    kept = [y for y, k in zip(ys, mask) if k]
    require(kept, "no compatible hypothesis")
    level = (
        "unique"
        if len(kept) == 1
        else (
            "equivalent"
            if all(max(abs(a - b) for a, b in zip(row, kept[0])) <= 1e-9 for row in kept)
            else "insufficient"
        )
    )
    return mask, level


def reference_answer(q, key):
    if q["task"] == "predict":
        c = q["required"]
        return truth(q["device"], q["params"], c["channel"], c["port"], q["grids"][c["grid"]])
    if q["task"] == "diagnose":
        return support(q)[0]
    return key["witness"]


def grade(q, key, v):
    task = q["task"]
    ok = numbers(v, q["length"]) and (task != "diagnose" or all(z in (0, 1) for z in v))
    r = dict(
        valid=int(ok),
        success=0,
        reason="invalid",
        rmse=None,
        held=None,
        feasible=None,
        public_pass=None,
        unsupported=0,
        missed=0,
        added=0,
        abstain=0,
        level=None,
    )
    if task == "diagnose":
        mask, r["level"] = support(q)
        if ok:
            r.update(
                success=int(mask == v),
                unsupported=int(sum(mask) > 1 and sum(v) == 1),
                missed=int(any(y > x for y, x in zip(mask, v))),
                added=int(any(y < x for y, x in zip(mask, v))),
                abstain=int(sum(v) == 0),
                reason="set_mismatch",
            )
    elif ok and task == "predict":
        loss = error(v, reference_answer(q, key))
        r.update(rmse=loss, success=int(loss <= TOL), reason="prediction")
    elif ok:
        if not inside(v, q["bounds"]):
            r.update(feasible=0, reason="bounds")
            return r
        visible = []
        held = []
        for ch, s in [("power", q)] + ([("field", q["secondary"])] if "secondary" in q else []):

            def observe(p, x):
                return truth(q["device"], p, ch, s["port"], x)

            visible.append(error(observe(v, s["x"]), s["target"]))
            held.append(error(observe(v, key["hold"]), observe(key["witness"], key["hold"])))
        r.update(
            feasible=1,
            rmse=max(visible),
            held=max(held),
            public_pass=int(max(visible) <= TOL),
            success=int(max(visible + held) <= TOL),
            reason="anchor" if max(visible) > TOL else "validation",
        )
    if r["success"]:
        r["reason"] = "ok"
    return r
