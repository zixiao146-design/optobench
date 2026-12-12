"""Public-input power fits. No simulation, held-out measurements or labels."""

from functools import lru_cache
import math
from types import SimpleNamespace

import numpy as np
from scipy.optimize import least_squares
from scipy.signal import find_peaks

from benchmarks.microring_v02.methods import fit as legacy_fit
from evaluations.microring_qwen.messages import ORIGINAL, evidence as old_table

FAMILIES = ("single", "split", "neighbor")
# Public detuning grid, independent of the frame and the fitting points.
TEST = (np.arange(97) * 10 + 32.5) * 0.000625 - 0.32


def inputs(obs):
    x, y = np.asarray(obs["x"], float), np.asarray(obs["y"], float)
    if x.ndim != 1 or x.shape != y.shape or len(x) < 12 or len(np.unique(x)) != len(x):
        raise ValueError("Invalid public power sweep")
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("Missing or nonfinite readings")
    order = np.argsort(x)
    raw, lsb, blur = map(float, (obs["sigma"], obs["lsb"], obs["resolution"]))
    if not (raw > 0 and lsb >= 0 and blur >= 0 and math.isfinite(raw + lsb + blur)):
        raise ValueError("Invalid noise or line spread")
    if obs["response"] not in ("gaussian", "boxcar"):
        raise ValueError("Unknown instrument response")
    return x[order], y[order], math.hypot(raw, lsb / math.sqrt(12))


@lru_cache(32)
def kernel(width, kind):
    if width == 0:
        return np.zeros(1), np.ones(1)
    # Convolve intensities, not fields. Width denotes the full FWHM.
    if kind == "boxcar":
        nodes, weights = np.polynomial.legendre.leggauss(13)
        return width / 2 * nodes, weights / 2
    nodes, weights = np.polynomial.hermite.hermgauss(
        9 if width <= 0.006 else 23 if width <= 0.015 else 51
    )
    return width / np.sqrt(4 * np.log(2)) * nodes, weights / np.sqrt(np.pi)


def fields(family, p, x):
    """Bare through field and derivatives in parameter order, omitting gain and tilt."""
    w, c, z = p[:3]
    if family == "neighbor":
        # Rational two-pole through amplitude. z2 is an absolute coordinate.
        v, d, b = p[5:]
        u = 0.5 * w * (1 + c) + 1j * (x - z)
        h = 0.5 * v * (1 + d) + 1j * (x - b)
        a, t = 0.5 * w * (1 - c), 0.5 * v * (1 - d)
        g = u * h
        k = a * h + t * u
        div = g + k

        def derivative(dg, dk):
            return 2 * (k * dg - g * dk) / (div * div)

        return (g - k) / div, (
            derivative(0.5 * (1 + c) * h, 0.5 * ((1 - c) * h + (1 + c) * t)),
            derivative(0.5 * w * h, 0.5 * w * (t - h)),
            derivative(-1j * h, -1j * t),
            derivative(0.5 * (1 + d) * u, 0.5 * ((1 - d) * u + (1 + d) * a)),
            derivative(0.5 * v * u, 0.5 * v * (a - u)),
            derivative(-1j * u, -1j * a),
        )

    a, t = math.exp(-0.5 * w * (1 + c)), math.exp(-0.5 * w * (1 - c))
    delay = a * np.exp(-1j * (x - z))

    def pole(r):
        den = 1 - t * r
        dr = (t * t - 1) * r / (den * den)
        dt = (1 - r * r) * t / (den * den)
        return (
            (t - r) / den,
            -0.5 * ((1 + c) * dr + (1 - c) * dt),
            0.5 * w * (dt - dr),
            1j * dr,
        )

    if family == "single":
        h, *j = pole(delay)
        return h, j
    if family != "split":
        raise ValueError("Unknown family")
    phase = np.exp(1j * p[5])
    one, two = pole(delay * phase), pole(delay / phase)
    h, *j = [(a + b) * 0.5 for a, b in zip(one, two, strict=True)]
    return h, (*j, (one[-1] - two[-1]) * 0.5)


def response(family, p, x, resolution, kind):
    offsets, weights = kernel(resolution, kind)
    h, derivatives = fields(family, p, x[:, None] + offsets)
    base = (abs(h) ** 2) @ weights
    line = p[3] + p[4] * x
    grad = [2 * ((h.conj() * value).real @ weights) * line for value in derivatives]
    return base * line, np.column_stack([*grad[:3], base, base * x, *grad[3:]])


def legacy(x, y, sigma):
    """R1 power-only table, using the same precision and n as the public input."""
    initial = dict(x=x.tolist(), values=y.tolist(), channel="power")
    instrument = dict(
        power_floor=0.0,
        power_sigma=sigma,
        reference_link="unavailable",
        phase_coherent=False,
        ref_mean=[0.0, 0.0],
        ref_std=[0.75, 0.55],
    )
    start = dict(initial=initial, instrument=instrument)
    candidates = legacy_fit(start)
    template = SimpleNamespace(fits=candidates, scalar=False)
    table = old_table(start, {}, template, ORIGINAL, False)
    plain = {}
    for family, candidate in zip(
        ("single", "split"),
        (candidates[0], max(candidates[2:], key=lambda v: v.log_weight)),
        strict=True,
    ):
        p = list(map(float, candidate.params))
        if family == "split":
            p[1] *= 1 if candidate.branch == "under" else -1
            p.append(float(candidate.split))
        plain[family] = dict(
            par=p,
            chi2=float(
                -2 * candidate.log_weight
                - (math.log(len(x)) if family == "split" else 0)
            ),
        )
    return table, plain


def optimize(family, starts, x, y, sigma, resolution, kind):
    bounds = [(0.004, 0.24), (-0.98, 0.98), (-0.09, 0.09), (0.65, 1.35), (-0.9, 0.9)]
    if family == "single":
        bounds[1] = (0.000001, 0.98)
    if family == "split":
        bounds.append((0.0, 0.175))
    if family == "neighbor":
        bounds.extend([(0.004, 0.24), (-0.98, 0.98), (-0.29, 0.29)])
    lo, hi = np.array(bounds).T

    # Cache the joint evaluation only at an identical parameter vector.
    last = None

    def objective(params):
        nonlocal last
        if last is None or not np.array_equal(params, last[0]):
            pred, jac = response(family, params, x, resolution, kind)
            last = (params.copy(), pred - y, jac)
        return last

    solutions = []
    for seed in starts:
        out = least_squares(
            lambda p: objective(p)[1],
            np.clip(seed, lo, hi),
            bounds=(lo, hi),
            jac=lambda p: objective(p)[2],
            max_nfev=48,
            ftol=2e-6,
            xtol=2e-6,
        )
        solutions.append(out)
    best = min(solutions, key=lambda opt: opt.cost)
    chi2 = float(2 * best.cost / sigma**2)
    if not np.isfinite(chi2):
        raise ValueError("nonfinite fit")
    return dict(
        par=best.x.tolist(),
        chi2=chi2,
        converged=bool(best.success),
        nfev=sum(int(v.nfev) for v in solutions),
    )


def seeds(x, y):
    # All candidate families see only the sampled coordinates. Locate two distinct troughs.
    peaks, info = find_peaks(-y, prominence=0)
    deepest = int(np.argmin(y))
    other = next(
        (
            i
            for i in peaks[np.argsort(-info["prominences"])]
            if abs(x[i] - x[deepest]) > 0.021
        ),
        None,
    )
    if other is None:
        other = int(np.argmin(np.where(abs(x - x[deepest]) > 0.05, y, np.inf)))
    left, right = sorted((float(x[deepest]), float(x[other])), key=abs)
    midpoint = (left + right) * 0.5
    split = [0.032, -0.3, midpoint, 1.0, 0.0, max(abs(left - right) * 0.5, 0.012)]
    neighbor = [0.03, 0.38, left, 1.0, 0.0, 0.033, 0.38, right]
    return split, neighbor


@lru_cache(maxsize=32)
def cache_fit(axis, readings, sigma, resolution, kind):
    x, y = np.asarray(axis), np.asarray(readings)
    legacy_table, ordinary = legacy(x, y, sigma)
    single = ordinary["single"]["par"]
    double = ordinary["split"]["par"]
    d, n = seeds(x, y)
    starts = {
        "single": [single],
        "split": [double, d],
        "neighbor": [n, [n[0], -0.38, *n[2:]]],
    }
    fits = {"ordinary": ordinary}
    for family in FAMILIES:
        row = optimize(family, starts[family], x, y, sigma, resolution, kind)
        k = len(row["par"])
        row.update(k=k, bic=row["chi2"] + k * math.log(len(x)))
        fits[family] = row
    return legacy_table, fits


def fit(obs):
    from copy import deepcopy

    x, y, sigma = inputs(obs)
    return deepcopy(
        cache_fit(tuple(x), tuple(y), sigma, float(obs["resolution"]), obs["response"])
    )
