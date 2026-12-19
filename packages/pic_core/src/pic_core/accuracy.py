"""Preflight engineering budget for the passive ring transfer, not a calibration."""

import math

UNIT_ROUNDOFF = 2.0**-53
FIELD_TARGET = 1e-8


def ring_budget(norm):
    """Bound amplification over all detunings, using the worst phase scale in the sweep."""
    p = norm["parameters"]
    t = p["t"]
    if norm["model"]["name"] == "ring_phase":
        # Here the angle itself is the exact normalized input. No beta*L is formed.
        index, phase_scale, tau = 0, 0.0, 0.0
        floor = (1 - t) + t * (1 - p["a"])
    else:
        length, l0 = p["length_m"], p["lambda0_m"]
        tau = p["alpha_power_per_m"] * length / 2
        # exp(-tau) <= 1/(1+tau). This form avoids cancellation against unity.
        floor = (1 - t + tau) / (1 + tau)

        def scale(wave):
            n = p["n0"] + (p["n0"] + p["ng0"]) * abs(wave - l0) / l0
            return 2 * math.pi * length / wave * n

        index, phase_scale = max(
            enumerate(map(scale, norm["sweep"]["values"])), key=lambda item: item[1]
        )

    # Account for phase formation, attenuation, elementary functions and complex
    # products. For |N/D| <= 1, perturbations <= e in N and D cost <= 2e/(|D|-e).
    u = UNIT_ROUNDOFF
    e = 16 * u * (1 + tau + phase_scale) + 8 * u
    bound = 2 * e / (floor - e) + 32 * u if floor > e else None
    return dict(
        policy="ring-binary64-v1",
        status="PASS" if bound is not None and bound <= FIELD_TARGET else "REJECT",
        target_abs=FIELD_TARGET,
        estimated_abs=bound,
        denominator_floor=floor,
        perturbation=e,
        phase_scale_rad=phase_scale,
        worst_index=index,
    )
