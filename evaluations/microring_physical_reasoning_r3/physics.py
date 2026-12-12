"""Judge-only forward model and a minimal readout boundary, for independent R3 groups."""

from dataclasses import dataclass
import hashlib

import numpy as np
from scipy.ndimage import gaussian_filter1d

from benchmarks.microring_v02.measurements import evenly
from evaluations.microring_observability_r2.sampling import permitted, select

X = np.linspace(-0.32, 0.32, 1025)
TEST = (np.arange(97) * 10 + 32.5) * 0.000625 - 0.32
SCHEMES = ("M0-49", "M1-49", "M3-25", "M4-49", "M1-97", "M7-1025")
PHASES = ("none", "known", "unknown", "shared")
STRATA = tuple(
    t
    for b in range(5)
    for t in (
        "single",
        "compact",
        "neighbor",
        "critical" if b < 3 else "single",
        "wide",
        "neighbor",
        "single",
        "weak" if b < 3 else "wide",
    )
)
STEP = 0.0003125
GRID = np.arange(-1440, 1441) * STEP


@dataclass
class Frame:
    metadata: dict
    clean: np.ndarray
    ideal: np.ndarray
    observed: np.ndarray
    validation: np.ndarray
    held_field: np.ndarray
    field: complex | None
    reference: complex | None


def coefficients(w, c):
    return np.exp(-w * (1 + c) / 2), np.exp(-w * (1 - c) / 2)


def field(x, kind, w, c, g=0, d=0, w2=0.04, c2=0.25):
    """Through amplitude; x is relative to the bare main resonance."""
    if kind == "neighbor":
        # Uncoupled bare modes share one radiative channel; its damping includes cross-terms.
        s = w * (1 - c) / (w * (1 + c) + 2j * x) + w2 * (1 - c2) / (
            w2 * (1 + c2) + 2j * (x - d)
        )
        return (1 - s) / (1 + s)
    a, t = coefficients(w, c)

    def response(f):
        roundtrip = a * np.exp(-1j * f)
        return (t - roundtrip) / (1 - t * roundtrip)

    if kind == "single":
        return response(x)
    if kind == "split":
        return (response(x - g) + response(x + g)) * 0.5
    raise ValueError(kind)


def external_field(x, kind, w, c, g=0, d=0, w2=0.04, c2=0.25):
    """Alternative implementation using outgoing amplitudes of the 2 × 2 response matrix."""
    if kind == "neighbor":
        # Invert the complex symmetric loss + detuning matrix for a rank-one drive.
        e = w * (1 - c) / 2
        f = w2 * (1 - c2) / 2
        p = w + 1j * x
        q = w2 + 1j * (x - d)
        return 1 - 2 * (e * q + f * p - 2 * e * f) / (p * q - e * f)
    t = np.exp(-w * (1 - c) / 2)
    r = np.exp(-w * (1 + c) / 2) * (np.cos(x) - 1j * np.sin(x))
    cosine = 1 if kind == "single" else np.cos(g)
    return t - (1 - t * t) * (r * cosine - t * r * r) / (
        1 - 2 * t * r * cosine + (t * r) ** 2
    )


def arguments(m):
    return (
        m[k]
        for k in ("kind", "width", "contrast", "g", "offset", "width2", "contrast2")
    )


def blur(values, resolution, response, external):
    if response == "boxcar":
        # Exact overlap of the rectangular instrument with cells of the fine grid.
        radius = resolution / (2 * STEP)
        j = np.arange(-int(np.ceil(radius)), int(np.ceil(radius)) + 1)
        kernel = np.clip(radius + 0.5 - abs(j), 0, 1)
    elif external:
        sigma = resolution / (STEP * np.sqrt(8 * np.log(2)))
        j = np.arange(-int(np.ceil(5 * sigma)), int(np.ceil(5 * sigma)) + 1)
        kernel = np.exp(-0.5 * (j / sigma) ** 2)
    else:
        return gaussian_filter1d(
            values, resolution / (STEP * np.sqrt(8 * np.log(2))), truncate=5
        )
    return np.convolve(values, kernel / kernel.sum(), mode="same")


def sample(m, x, profile):
    return np.interp(x, GRID, profile) * (m["gain"] + m["slope"] * x)


def read(clean, sigma, lsb, rng):
    noisy = clean + sigma * rng.normal(size=len(clean))
    if lsb:
        noisy = lsb * np.rint(noisy / lsb)
    return np.maximum(noisy, 0.0)


def generate(seed, i, *, ood=None, repeat=0, noise_scale=1.0):
    """Generate independently seeded groups, keeping repeat and validation on separate streams."""
    domains = (None, "parameter", "instrument", "external", "equivalent")
    key = [int(seed), int(i), domains.index(ood), 0x5233]
    rng, validation, measurement = [
        np.random.default_rng(np.random.SeedSequence(key + path))
        for path in ([1], [2], [3, int(repeat)])
    ]
    label = STRATA[i % 40]
    kind = {
        "weak": "split",
        "wide": "split",
        "compact": "split",
        "critical": "single",
    }.get(label, label)
    # Each cycle contains all phases ten times. The offset rotates between cycles.
    phase = PHASES[(i + int(i // 40) + int(i % 40 // 8)) % 4]
    compact = label == "compact" or (kind != "split" and rng.random() < 0.30)
    w = np.exp(rng.uniform(*np.log((0.0085, 0.0135) if compact else (0.017, 0.067))))
    z = rng.uniform(-0.012, -0.006) if compact else rng.uniform(-0.05, 0.05)
    magnitude = (
        rng.uniform(0.002, 0.075) if label == "critical" else rng.uniform(0.13, 0.72)
    )
    under = bool(rng.integers(2))
    c = magnitude if under else -magnitude
    if ood == "parameter":
        w = rng.uniform(0.006, 0.0075) if compact else rng.uniform(0.069, 0.087)
        z = rng.choice([-1, 1]) * rng.uniform(0.052, 0.075)
    g = 0.0
    if label == "compact":
        g = rng.uniform(0.022, 0.029)
    elif label == "wide":
        g = rng.uniform(0.033, 0.121)
    elif label == "weak":
        g = w * rng.uniform(0.04, 0.42)
    offset = float(rng.choice([-1, 1]) * rng.uniform(0.02, 0.17))
    w2 = rng.uniform(0.013, 0.055)
    c2 = rng.uniform(0.15, 0.74) * int(rng.choice([-1, 1]))
    resolution = float(rng.choice([0.00125, 0.003, 0.005, 0.0125, 0.025]))
    sigma = float(rng.choice([0.002, 0.006, 0.012]))
    q = float(rng.choice([0, 0.002, 0.012]))
    fnoise = 0.02
    m = dict(
        group=hashlib.sha256(f"r3/{seed}/{i}/{ood}".encode()).hexdigest()[:20],
        kind=kind,
        stratum=label,
        phase=phase,
        ood=ood,
        width=float(w),
        contrast=float(c),
        center=float(z),
        under=under,
        g=float(g),
        offset=offset,
        width2=float(w2),
        contrast2=float(c2),
        resolution=resolution,
        response="boxcar" if ood == "instrument" else "gaussian",
        sigma=float(sigma * noise_scale),
        lsb=q,
        field_sigma=float(fnoise * noise_scale),
        gain=float(rng.uniform(0.98, 1.02)),
        slope=float(rng.uniform(-0.08, 0.08)),
        drift=float(validation.normal(0, 0.00045)),
    )
    if ood == "equivalent":
        # Preserve all ordinary domains. Only this dedicated stress panel uses matched poles.
        w = float(rng.uniform(0.010, 0.0135))
        g = float(rng.uniform(0.064, 0.087))
        c = float(rng.uniform(0.54, 0.595))
        z = float(rng.uniform(-0.015, 0.015))
        h = float(np.hypot(g, 0.25 * w * (1 - c)) * rng.choice([-1, 1]))
        sigma = 0.012
        m.update(
            stratum="equivalent",
            kind="split",
            phase="none",
            resolution=0.005,
            sigma=float(sigma * noise_scale),
            lsb=0.002,
            width=w,
            contrast=c,
            under=True,
            g=g,
            center=z,
            offset=2 * h,
            width2=w,
            contrast2=(1 + c) / 2,
        )
        if i % 2:
            m = counterpart(m)
    return render(m, measurement, validation, sigma, fnoise)


def counterpart(m):
    """One unscored near-equivalent alternative per stress group. Never a second device."""
    if m["ood"] != "equivalent":
        raise ValueError("Only available for the physical ambiguity controls")
    half = m["offset"] / 2
    if m["kind"] == "split":
        return dict(
            m,
            kind="neighbor",
            center=m["center"] - half,
            g=0.0,
            contrast=m["contrast2"],
        )
    c = 2 * m["contrast"] - 1
    shift = float(np.sqrt(half**2 - (m["width"] * (1 - c) / 4) ** 2))
    return dict(m, kind="split", center=m["center"] + half, g=shift, contrast=c)


def render(m, measurement, validation, validation_sigma, validation_field_sigma):
    external = m["ood"] == "external"
    response = external_field if external else field
    kind, w, c, g, d, w2, c2 = arguments(m)
    # One canonical branch computes both twins' intensities. No last-bit branch information.
    a = (kind, w, abs(c) if kind == "single" else c, g, d, w2, c2)
    raw = abs(response(GRID - m["center"], *a)) ** 2
    projected = blur(raw, m["resolution"], m["response"], external)
    clean = sample(m, X, projected)
    y = read(clean, m["sigma"], m["lsb"], measurement)
    second = TEST - m["drift"]
    valid = read(sample(m, second, projected), validation_sigma, m["lsb"], validation)
    h = response(second - m["center"], *arguments(m))
    h = h + validation_field_sigma * (
        validation.normal(size=len(TEST)) + 1j * validation.normal(size=len(TEST))
    )
    # Unknown and shared twins carry opposite but equally likely reference phasors.
    unit = np.exp(1j * measurement.uniform(-np.pi, np.pi))
    if m["phase"] in ("shared", "unknown"):
        ref = unit * (-1 if kind == "single" and c < 0 else 1)
        reading = unit * response(0.0, *a)
    else:
        ref = 1 + 0j
        reading = response(0.0, *arguments(m))
    reading += m["field_sigma"] * complex(*measurement.normal(size=2))
    return Frame(
        m,
        clean,
        sample(m, X, raw),
        y,
        valid,
        h,
        complex(reading) if m["phase"] != "none" else None,
        complex(ref) if m["phase"] == "shared" else None,
    )


def selected(frame, scheme):
    if scheme not in SCHEMES:
        raise ValueError(scheme)
    method, n = scheme.split("-")
    return select(X, frame.observed, method, None if method == "M7" else int(n))


def cartesian(z):
    return None if z is None else [float(z.real), float(z.imag)]


def observe(frame, scheme="M1-49"):
    idx = selected(frame, scheme)
    m = frame.metadata
    return dict(
        x=X[idx].tolist(),
        y=frame.observed[idx].tolist(),
        **{
            k: m[k]
            for k in ("sigma", "lsb", "resolution", "response", "phase", "field_sigma")
        },
        field=cartesian(frame.field),
        reference=cartesian(frame.reference),
        field_x=0.0 if frame.field is not None else None,
    )


def cost(frame, scheme):
    idx = selected(frame, scheme)
    ok = permitted(X)
    monitor = (
        evenly(ok[abs(X[ok]) >= 0.255], 16) if scheme == "M0-49" else np.array([], int)
    )
    return dict(
        diagnostic=len(idx),
        monitor=len(monitor),
        unique=len(np.union1d(idx, monitor)),
        locate=int(frame.field is not None),
        calibration=int(frame.reference is not None),
        extra=int(frame.field is not None),
    )
