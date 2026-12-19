"""Stateless high-level tools. No bank, grading or filesystem dependency."""

import math
from ..v1.physics import field, rms
from ..v1.methods import invert
from ..v1.common import require
from .core import DEFAULT, OPS, TOL, WIDE, inside


def response(device, p, channel, port, x, mode="single"):
    ans = []
    for a in x:
        value = field(device, p, a, mode)[port]
        ans.extend([abs(value) ** 2] if channel == "power" else [value.real, value.imag])
    return ans


def configure(q, msg):
    name = msg.get("op")
    require(name in OPS[q["task"]], "tool_name")
    base = DEFAULT[name]
    require(set(msg) <= {"op", "values", *base}, "fields")
    cfg = {k: msg.get(k, v) for k, v in base.items()}
    port = cfg.get("port", 0)
    require(type(port) is int and port in ([0, 1] if q["device"] == "mzi" else [0]), "port")
    require(
        cfg.get("channel", "power") in ("power", "field")
        and cfg.get("grid", "base") in ("base", "offset"),
        "axis",
    )
    if name == "check":
        require(inside(msg.get("values"), WIDE[q["device"]]), "check_bounds")
    else:
        require(msg.get("values", []) == [], "empty_values")
    if "profile" in cfg:
        require(
            cfg["profile"] == "nominal" or (cfg["profile"] == "process" and "secondary" in q),
            "profile",
        )
    return cfg


def counts(q, name, cfg):
    if name == "forward":
        n = len(q["grids"][cfg["grid"]])
    elif name == "test":
        n = len(q["candidates"]) * len(q["x"])
    else:
        n = (len(q["x"]) + (len(q["secondary"]["x"]) if cfg["profile"] == "process" else 0)) * (
            2 if name == "design" else 1
        )
    return dict(evaluations=n, analytic=int(name == "design"), iterations=0)


def _design(q, name, cfg, msg):
    d = q["device"]
    port = cfg["port"]
    if name == "design":
        p = invert(dict(device=d, x=q["x"], channel="power", target=q["target"]))
        if port:
            p[2] = math.atan2(-math.sin(p[2]), -math.cos(p[2]))
        candidates = [p, [p[1], p[0], *p[2:]]]
    else:
        candidates = [msg["values"]]
    process = cfg["profile"] == "process"

    def evaluate(p):
        primary = rms(response(d, p, "power", port, q["x"]), q["target"])
        bounds = inside(p, q["bounds"] if process else WIDE[d])
        other = None
        if process:
            s = q["secondary"]
            other = rms(response(d, p, "field", s["port"], s["x"]), s["target"])
        loss = max(primary, other or 0.0)
        return dict(
            parameters=p,
            power_rmse=primary,
            field_rmse=other,
            in_bounds=bounds,
            meets_config=bounds and loss <= TOL,
        )

    return min(
        map(evaluate, candidates),
        key=lambda r: (not r["meets_config"], not r["in_bounds"], r["field_rmse"] or 0.0),
    )


def compute(q, msg, cfg):
    """Replacement backends implement this interface with the same declared bounds."""
    d = q["device"]
    op = msg["op"]
    if op == "forward":
        y = response(d, q["params"], cfg["channel"], cfg["port"], q["grids"][cfg["grid"]])
        return dict(
            status="computed", units="normalized_" + cfg["channel"], dimension=len(y), response=y
        )
    if op == "test":
        ratios = []
        for m, p in q["candidates"]:
            y = response(d, p, q["channel"], q["port"], q["x"], m)
            ratios.append(
                max(abs(a - b) for a, b in zip(y, q["readings"], strict=True)) / q["bound"]
            )
        return dict(
            status="evaluated",
            units="error/bound",
            dimension=3,
            max_ratio=ratios,
            compatible_indices=[i + 1 for i, v in enumerate(ratios) if v <= 1 + 1e-10 / q["bound"]],
        )
    return dict(
        status="analytic" if op == "design" else "checked",
        units="transmission" if d == "ring" else "transmission,transmission,rad",
        dimension=q["length"],
        **_design(q, op, cfg, msg),
    )
