"""Sensitivity control at 49 points: same two families with the measured line-spread function."""

import numpy as np
from scipy.optimize import least_squares

NODES, WEIGHTS = np.polynomial.hermite.hermgauss(9)
WEIGHTS = WEIGHTS / np.sqrt(np.pi)


def response(params, x, resolution):
    """Instrument response and analytic Jacobian. Width and signed contrast are fit jointly."""
    w, c, z, gain, tilt = params[:5]
    a, t = np.exp(-0.5 * w * (1 + c)), np.exp(-0.5 * w * (1 - c))
    sig = resolution / np.sqrt(8 * np.log(2))
    delay = np.exp(-1j * (x[:, None] - z + np.sqrt(2) * sig * NODES))

    def eigen(d):
        den = 1 - a * t * d
        h = (t - a * d) / den
        da = (t * t - 1) * d / den**2
        dt = (1 - (a * d) ** 2) / den**2
        return np.array([h, da, dt, 1j * a * da])

    if len(params) == 6:
        e = np.exp(1j * params[5])
        plus, minus = eigen(delay * e), eigen(delay / e)
        h, da, dt, dz = (plus + minus) * 0.5
        ds = 0.5 * (plus[3] - minus[3])
    else:
        h, da, dt, dz = eigen(delay)
    base = (abs(h) ** 2) @ WEIGHTS
    envelope = gain + tilt * x

    def power_grad(value):
        return 2 * ((h.conj() * value).real @ WEIGHTS) * envelope

    cols = [
        power_grad(-0.5 * (a * (1 + c) * da + t * (1 - c) * dt)),
        power_grad(0.5 * w * (t * dt - a * da)),
        power_grad(dz),
        base,
        base * x,
    ]
    if len(params) == 6:
        cols.append(power_grad(ds))
    return base * envelope, np.column_stack(cols)


def diagnostic(x, y, sigma, resolution, initial, test):
    """Public extra start on each side of the nominal center, never on judge valley coordinates."""
    low = [0.02, -0.95, -0.065, 0.6, -0.9, 0.0]
    high = [0.32, 0.95, 0.065, 1.5, 0.9, 0.17]

    def optimize(params):
        def residual(p):
            nonlocal jac
            pred, jac = response(p, x, resolution)
            return pred - y

        jac = None
        # Accepted point is the last residual evaluated on each trust-region step.
        result = least_squares(
            residual,
            params,
            jac=lambda p: jac,
            bounds=(low[: len(params)], high[: len(params)]),
            max_nfev=45,
            ftol=2e-5,
            xtol=2e-5,
        )
        return 2 * result.cost / sigma**2, result

    def parameters(candidate):
        w, c, z, g, t = candidate.params
        return [w, c if candidate.branch == "under" else -c, z, g, t]

    single, a = optimize(parameters(initial[0]))
    d0 = parameters(initial[1]) + [initial[1].split]
    original, b = optimize(d0)
    i = np.argmin(np.where(x < 0, y, np.inf))
    j = np.argmin(np.where(x > 0, y, np.inf))
    extra = [
        0.035,
        -0.22,
        np.clip((x[i] + x[j]) / 2, -0.055, 0.055),
        1.0,
        0.0,
        np.clip((x[j] - x[i]) / 2, 0.022, 0.14),
    ]
    alt, c = optimize(extra)
    best = b if original <= alt else c
    before = single - original - np.log(len(x))
    after = single - min(original, alt) - np.log(len(x))
    pred, _ = response(best.x if after > 10 else a.x, test, resolution)
    return dict(
        corrected_alarm=int(after > 10),
        restart_flip=int(after > 10 >= before),
        corrected_gain=after,
        primary_gain=before,
        refit_limit=int(not (a.success and best.success)),
    ), pred
