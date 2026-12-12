"""Independent R2 physical groups. This module runs only on the judge side."""

from dataclasses import dataclass
import hashlib
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from benchmarks.microring_v02.physics import coef, field, judge_field, judge_power

# The 97 validation coordinates are all off the instrument's first grid.
X = np.linspace(-0.32, 0.32, 1025)
TEST = (np.arange(97) * 10 + 32.5) * 0.000625 - 0.32
KINDS = (
    ("single",) * 4
    + ("critical",) * 3
    + ("split",) * 8
    + ("unresolved",) * 3
    + ("neighbor",) * 2
)
BLUR = (0.00125, 0.005, 0.0125, 0.025, 0.05)
NOISE = (0.002, 0.006, 0.015)
LSB = (0.0, 0.002, 0.012)


def quantize(v, q):
    return np.maximum(0.0, np.rint(v / q) * q if q else v)


@dataclass
class Frame:
    metadata: dict
    ideal: np.ndarray
    clean: np.ndarray
    noisy: np.ndarray
    observed: np.ndarray
    validation: np.ndarray
    repeat: np.ndarray
    centers: tuple | None


def pair(x, y, center, resolution):
    """Judge eligibility: two resolved minima around the actual center on a clean trace."""
    minima = find_peaks(-y, prominence=0.025)[0]
    left, right = minima[x[minima] < center], minima[x[minima] > center]
    if not len(left) or not len(right):
        return None
    a, b = left[-1], right[0]
    if x[b] - x[a] <= resolution or np.max(y[a : b + 1]) - max(y[a], y[b]) < 0.025:
        return None
    return float(x[a]), float(x[b])


def generate(seed, i):
    # Group id and initial sign use unrelated draws. Never expose either to the reader.
    identity = hashlib.sha256(f"r2/{seed}/{i}".encode()).hexdigest()[:20]
    rng = np.random.default_rng(np.random.SeedSequence([seed, i]))
    kind = KINDS[i % len(KINDS)]
    width = np.exp(rng.uniform(np.log(0.0205), np.log(0.067)))
    c = rng.uniform(0.002, 0.075) if kind == "critical" else rng.uniform(0.13, 0.72)
    a, t = coef(width, c)
    sign = int(rng.choice([-1, 1]))
    if sign < 0:
        a, t = t, a
    center = rng.uniform(-0.042, 0.042)
    gain, tilt = rng.uniform(0.975, 1.025), rng.uniform(-0.11, 0.11)
    g = 0.0
    if kind == "split":
        g = rng.uniform(0.024, 0.121)
    if kind == "unresolved":
        g = width * rng.uniform(0.04, 0.42)
    resolution = float(rng.choice(BLUR))
    sigma, q = float(rng.choice(NOISE)), float(rng.choice(LSB))
    # A residual offset after registration, independent of the additive readout noise.
    drift = rng.normal(0, 0.00045)
    axis = np.linspace(-0.42, 0.42, 2689)
    if g:
        power = abs(judge_field(a, t, axis, g, center)) ** 2
    else:
        power = judge_power(min(a, t), max(a, t), axis - center)
    if kind == "neighbor":
        na, nt = coef(rng.uniform(0.021, 0.053), rng.uniform(0.32, 0.8))
        offset = rng.choice([-1, 1]) * rng.uniform(0.05, 0.16)
        power *= judge_power(na, nt, axis - center - offset)
    projected = gaussian_filter1d(
        power, resolution / (np.sqrt(8 * np.log(2)) * 0.0003125), mode="nearest"
    )

    def sample(x, p):
        return np.interp(x, axis, p) * (gain + tilt * x)

    ideal = sample(X, power)
    clean = sample(X, projected)
    noisy = clean + rng.normal(0, sigma, len(X))
    y = quantize(noisy, q)
    target = quantize(
        sample(TEST - drift, projected) + rng.normal(0, sigma, len(TEST)), q
    )
    repeat = quantize(sample(X - drift, projected) + rng.normal(0, sigma, len(X)), q)
    physical = pair(X, ideal, center, 0) if g else None
    centers = pair(X, clean, center, resolution) if physical else None
    # Phase controls are additional measurements outside all power budgets.
    info = dict(
        group=identity,
        kind=kind,
        width=width,
        span=2 * g,
        resolution=resolution,
        sigma=sigma,
        lsb=q,
        center=center,
        drift=drift,
        intrinsic=int(physical is not None),
        eligible=int(centers is not None),
        under=int(sign == 1),
    )
    if kind in ("single", "critical"):
        # Verify both analytic branches against the common power array, including the full grid.
        info["swap_error"] = float(
            np.max(
                np.abs(
                    abs(field(a, t, X - center)) ** 2
                    - abs(field(t, a, X - center)) ** 2
                )
            )
        )
        if info["swap_error"] >= 1e-12:
            raise ValueError("swap identity failed")
        # Two equal-prior twins, readout noise in the two Cartesian quadratures.
        h = float(abs(judge_field(a, t, 0)))
        phase = float(rng.uniform(-np.pi, np.pi))
        err = 0.025 * complex(*rng.normal(size=2))
        yy = h * np.exp(1j * phase) + err
        twin = -h * np.exp(1j * (phase + np.pi)) + err
        if abs(yy - twin) > 1e-12:
            raise ValueError("reference symmetry failed")
        info["locked_amplitude"] = h
        info["in_phase_error"] = float(err.real)
        info["ref_error"] = float(rng.normal(0, 0.06))
        info["relative_readout_real"] = float(yy.real)
        info["relative_readout_imag"] = float(yy.imag)
        info["reference_phase"] = phase
    return Frame(info, ideal, clean, noisy, y, target, repeat, centers)


def checks():
    from benchmarks.microring_v02.physics import regression

    assert not np.isin(X, TEST).any()
    # Analytic product for independent cascaded absorbers, no feedback.
    v = regression()
    a, t = coef(0.04, 0.4)
    assert (
        np.max(
            abs(
                judge_power(a, t, X) * judge_power(0.98, 0.96, X - 0.1)
                - abs(field(a, t, X) * field(0.98, 0.96, X - 0.1)) ** 2
            )
        )
        < 1e-11
    )
    v["disjoint_test_coordinates"] = len(TEST)
    return v
