"""Public forward calculator. It requires only participant-supplied arguments."""

import cmath
import math


def transfer(a: float, t: float, phi: float) -> complex:
    """Return the original complex through field for a round-trip phase in rad."""
    delay = cmath.exp(-1j * phi)
    return (t - a * delay) / (1 - a * t * delay)


def power(a: float, t: float, phi: float) -> float:
    return abs(transfer(a, t, phi)) ** 2


def field_values(a, t, points):
    fields = [transfer(a, t, phi) for phi in points]
    return [[value.real, value.imag] for value in fields]


def expected_values(a, t, spec):
    if spec["kind"] == "field":
        return field_values(a, t, spec["phi_rad"])
    if spec["state"] == "attenuated":
        return [power(a * spec["loss_factor"], t, phi) for phi in spec["phi_rad"]]
    # Choose one evaluation order so pure-power predictions are bitwise symmetric.
    low, high = sorted((a, t))
    return [power(low, high, phi) for phi in spec["phi_rad"]]
