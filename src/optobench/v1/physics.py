"""Public evaluators. Arrays are ordered by coordinate, then channel."""

import cmath
import math
from ..microring.physics import transfer


def field(family, params, x, mode="single"):
    if family == "mzi":
        u, v, delta = params
        b = v * cmath.exp(1j * (delta + x))
        return (u + b) / 2, (u - b) / 2
    a, t, *extra = params
    if mode == "single":
        h = transfer(a, t, x)
    elif mode == "split":
        h = (transfer(a, t, x - extra[0]) + transfer(a, t, x + extra[0])) / 2
    elif mode == "neighbor":
        a2, t2, shift = extra
        h = transfer(a, t, x) * transfer(a2, t2, x - shift)
    else:
        raise ValueError("mode")
    return (h,)


def forward(family, params, channel, xs, mode="single"):
    result = []
    for x in xs:
        ports = field(family, params, x, mode)
        if channel == "power":
            result.append(abs(ports[0]) ** 2)
        elif channel == "ports":
            result.extend(abs(z) ** 2 for z in ports)
        elif channel == "complex":
            z = ports[-1]
            result.extend([z.real, z.imag])
        else:
            raise ValueError("channel")
    return result


def evaluate(q, p):
    return forward(q["device"], p, q["channel"], q["x"])


def residuals(q):
    y = q["readings"]
    return [
        max(
            abs(a - b) for a, b in zip(y, forward(q["device"], p, q["channel"], q["x"], m), strict=True)
        )
        / q["bound"]
        for m, p in q["candidates"]
    ]


def rms(x, y):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(x, y, strict=True)) / len(y))
