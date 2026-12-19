"""公开题面 → 普通相位输入。此模块不持有裁判评分信息。"""

from math import atan2, sin, cos, sqrt, pi
import pic_core
from optobench.v1.methods import invert
from optobench.v11.core import WIDE, TOL, inside


def phase(device, params, x):
    if device == "ring":
        p = dict(zip(("a", "t"), params, strict=True))
        ports = ["through"]
    elif device == "mzi":
        p = dict(zip(("u", "v", "delta_rad"), params, strict=True))
        ports = ["out0", "out1"]
    else:
        raise ValueError("device")
    result = pic_core.simulate(
        device + "_phase",
        p,
        pic_core.SweepSpec("phase", "rad", list(x)),
        ports,
        ["complex", "power"],
    )
    if result.execution != "COMPLETED":
        raise ArithmeticError(result.diagnostics)
    return result


def residual(x, y):
    return sqrt(sum((a - b) ** 2 for a, b in zip(x, y, strict=True)) / len(y))


class PublicAdapter:
    def __init__(self):
        self.calls = []
        self.channels = []
        self.inversions = 0

    def _field(self, d, p, x):
        result = phase(d, p, x)
        norm = result.provenance["normalized"]
        self.calls.append(
            {
                "sha256": result.provenance["input_sha256"],
                "ports": norm["axes"]["outgoing"],
                "model": norm["model"]["name"],
                "version": result.provenance["version"],
                "cost": result.cost,
            }
        )
        c = result.quantities["complex"]
        return [
            [complex(a[0], b[0]) for a, b in zip(rr, ii, strict=True)]
            for rr, ii in zip(c["real"], c["imag"], strict=True)
        ]

    def measure(self, d, p, channel, port, x, model="single"):
        # Legacy effective spectra. No additional native mechanism claims.
        if model == "single" or (d == "mzi" and model == "mzi"):
            fields = self._field(d, p, x)
        elif d == "ring" and model == "split":
            lo = self._field(d, p[:2], [v - p[2] for v in x])
            hi = self._field(d, p[:2], [v + p[2] for v in x])
            fields = [[(a[0] + b[0]) / 2] for a, b in zip(lo, hi, strict=True)]
        elif d == "ring" and model == "neighbor":
            first = self._field(d, p[:2], x)
            second = self._field(d, p[2:4], [v - p[4] for v in x])
            fields = [[a[0] * b[0]] for a, b in zip(first, second, strict=True)]
        else:
            raise ValueError("candidate")
        self.channels.append((d, p, x, model, port, fields))
        if channel == "power":
            return [abs(row[port]) ** 2 for row in fields]
        if channel == "field":
            return [v for row in fields for v in (row[port].real, row[port].imag)]
        raise ValueError("channel")

    def compute(self, q, msg, cfg):
        if set(q) & {"witness", "hold", "key", "group", "answer", "level", "seed", "private"}:
            raise ValueError("non-public fields")
        d, op = q["device"], msg["op"]
        if op == "forward":
            values = self.measure(
                d, q["params"], cfg["channel"], cfg["port"], q["grids"][cfg["grid"]]
            )
            return dict(
                status="computed",
                units="normalized_" + cfg["channel"],
                dimension=len(values),
                response=values,
            )
        if op == "test":
            ratios = []
            for model, p in q["candidates"]:
                y = self.measure(d, p, q["channel"], q["port"], q["x"], model)
                ratios.append(
                    max(abs(a - b) for a, b in zip(y, q["readings"], strict=True)) / q["bound"]
                )
            return dict(
                status="evaluated",
                units="error/bound",
                dimension=len(ratios),
                max_ratio=ratios,
                compatible_indices=[
                    i + 1 for i, r in enumerate(ratios) if r <= 1 + 1e-10 / q["bound"]
                ],
            )
        if op not in ("design", "check"):
            raise ValueError("operation")
        port = cfg["port"]
        if op == "design":
            # v1.1 power anchors are essential to this specialised inverse.
            expected = [0.0, 0.066, 0.14] if d == "ring" else [0.0, pi / 2, pi, -pi / 2]
            if q["x"] != expected:
                raise ValueError("unsupported inverse anchors")
            self.inversions += 1
            p = invert(dict(device=d, x=q["x"], channel="power", target=q["target"]))
            if port:
                p[2] = atan2(-sin(p[2]), -cos(p[2]))
            candidates = [p, [p[1], p[0], *p[2:]]]
        else:
            candidates = [msg["values"]]
        process = cfg["profile"] == "process"
        solutions = []
        for p in candidates:
            power = residual(self.measure(d, p, "power", port, q["x"]), q["target"])
            field = None
            if process:
                s = q["secondary"]
                field = residual(self.measure(d, p, "field", s["port"], s["x"]), s["target"])
            bounds = inside(p, q["bounds"] if process else WIDE[d])
            solutions.append(
                dict(
                    parameters=p,
                    power_rmse=power,
                    field_rmse=field,
                    in_bounds=bounds,
                    meets_config=bounds and max(power, field or 0.0) <= TOL,
                )
            )
        best = min(
            solutions,
            key=lambda v: (not v["meets_config"], not v["in_bounds"], v["field_rmse"] or 0.0),
        )
        return dict(
            status="analytic" if op == "design" else "checked",
            dimension=q["length"],
            units="transmission" if d == "ring" else "transmission,transmission,rad",
            **best,
        )
