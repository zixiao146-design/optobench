"""Independent scalar identities for truth validation and judging."""

import math
from decimal import Decimal, localcontext


def reference_power(a, t, phi):
    interference = 2 * a * t * math.cos(phi)
    return (a * a + t * t - interference) / (1 + a * a * t * t - interference)


def reference_field(a, t, phi):
    cosine, sine = math.cos(phi), math.sin(phi)
    denominator = (1 - a * t) ** 2 + 4 * a * t * math.sin(phi / 2) ** 2
    real = (t * (1 + a * a) - a * (1 + t * t) * cosine) / denominator
    imag = a * (1 - t * t) * sine / denominator
    return complex(real, imag)


def verify_physics():
    from .physics import power, transfer

    a, t = 0.96, 0.98
    with localcontext() as context:
        context.prec = 45
        aa, tt = Decimal("0.96"), Decimal("0.98")
        high_precision = (tt - aa) / (1 - aa * tt)
        h0, p0 = float(high_precision), float(high_precision ** 2)
    phases = [-math.pi + 2 * math.pi * index / 2000 for index in range(2001)]
    errors = {
        "swapped_power_max_error": max(abs(power(a, t, x) - power(t, a, x)) for x in phases),
        "reference_power_max_error": max(
            abs(power(u, v, x) - reference_power(u, v, x))
            for u, v in ((a, t), (t, a)) for x in phases
        ),
        "reference_field_max_error": max(
            abs(transfer(u, v, x) - reference_field(u, v, x))
            for u, v in ((a, t), (t, a)) for x in phases
        ),
    }
    if any(error >= 1e-12 for error in errors.values()):
        raise ValueError(f"microring reference mismatch: {errors}")
    for u, v, sign in ((a, t, 1), (t, a, -1)):
        if abs(transfer(u, v, 0) - sign * h0) >= 1e-14 or abs(power(u, v, 0) - p0) >= 1e-14:
            raise ValueError("high-precision resonance regression failed")
        if not transfer(u, v, -0.017).imag < 0 < transfer(u, v, 0.017).imag:
            raise ValueError("phase sign regression failed")
    return {"points": len(phases), "h0_under": h0, "h0_over": -h0, "t0": p0, **errors}
