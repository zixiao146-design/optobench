"""Independent real-valued reference, admissibility and performance scoring."""

import math
from ..microring.reference import reference_field, reference_power
from .common import numbers, require


def reference(family, p, channel, points, mode="single"):
    arr = []
    for x in points:
        if family == "ring":
            a, t, *extra = p
            if mode == "split":
                y = (
                    abs((reference_field(a, t, x + extra[0]) + reference_field(a, t, x - extra[0])) / 2)
                    ** 2
                )
            elif mode == "neighbor":
                y = reference_power(a, t, x) * reference_power(extra[0], extra[1], x - extra[2])
            elif channel == "complex":
                z = reference_field(a, t, x)
                arr.extend((z.real, z.imag))
                continue
            else:
                y = reference_power(a, t, x)
            arr.append(y)
        else:
            u, v, b = p
            c = math.cos(x + b)
            if channel == "complex":
                arr.extend(((u - v * c) / 2, -v * math.sin(x + b) / 2))
            else:
                base = (u * u + v * v) / 4
                cross = u * v * c / 2
                arr.append(base + cross)
                if channel == "ports":
                    arr.append(base - cross)
    return arr


def compatible(q):
    """Feasibility in componentwise absolute error intervals incl. rounding."""
    fits = []
    for mode, params in q["candidates"]:
        y = reference(q["device"], params, q["channel"], q["x"], mode)
        if all(abs(a - b) <= q["bound"] + 1e-10 for a, b in zip(y, q["readings"], strict=True)):
            fits.append(y)
    require(fits, "empty support")
    same = all(max(abs(a - b) for a, b in zip(fits[0], r, strict=True)) <= 1e-9 for r in fits)
    state = "unique" if len(fits) == 1 else "equivalent" if same else "insufficient"
    return [
        int(reference(q["device"], p, q["channel"], q["x"], m) in fits) for m, p in q["candidates"]
    ], state


def error(a, b):
    return math.sqrt(math.fsum((x - y) ** 2 for x, y in zip(a, b, strict=True)) / len(b))


def feasible(q, p):
    return all(lo <= x <= hi for x, (lo, hi) in zip(p, q["bounds"], strict=True))


def grade(q, answer, private):
    task = q["task"]
    ok = (
        type(answer) is dict
        and set(answer) == {"op", "values"}
        and answer["op"] == "final"
        and numbers(answer["values"], q["length"])
    )
    if ok and task == "diagnose":
        ok = all(x in (0, 1) for x in answer["values"])
    result = dict(
        valid=int(ok),
        success=0,
        reason="invalid",
        rmse=None,
        validation_rmse=None,
        feasible=None,
        unsupported=None,
        evidence=None,
        abstain=None,
        visible_pass=None,
    )
    if task == "diagnose":
        support, evidence = compatible(q)
        result["evidence"] = evidence
        if ok:
            v = answer["values"]
            result.update(
                success=int(v == support),
                unsupported=int(sum(v) == 1 and sum(support) > 1),
                abstain=int(not any(v)),
                reason="ok" if v == support else "set_mismatch",
            )
    elif ok:
        v = answer["values"]

        def ref(p, x):
            return reference(q["device"], p, q["channel"], x)

        if task == "predict":
            loss = error(v, ref(q["params"], q["x"]))
            result.update(
                rmse=loss,
                success=int(loss <= q["tolerance"]),
                reason="ok" if loss <= q["tolerance"] else "prediction",
            )
        else:
            if not feasible(q, v):
                result.update(feasible=0, reason="constraint")
            else:
                # Verify the submitted design under independent operating points.
                hold = private["points"]
                visible = error(ref(v, q["x"]), q["target"])
                loss = error(ref(v, hold), ref(private["design"], hold))
                passed = max(visible, loss) <= q["tolerance"]
                result.update(
                    feasible=1,
                    success=int(passed),
                    rmse=visible,
                    validation_rmse=loss,
                    visible_pass=int(visible <= q["tolerance"]),
                    reason="ok" if passed else "anchor" if visible > q["tolerance"] else "validation",
                )
    return result
