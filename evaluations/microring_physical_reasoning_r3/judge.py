"""R3 independent calibrated counterfactual search, entirely on the judge side."""

from functools import lru_cache

import numpy as np
from scipy.signal import find_peaks

from evaluations.microring_real_chips.observations import morphology
from evaluations.microring_real_chips.checks.intake import visible_pair
from .physics import X, GRID, STEP

KINDS = ("single", "split", "neighbor")
CLOSE = 3.29
CLEAR = 5.0
LOG_ODDS = np.log(19.0)


def transfer(family, p, x, locked=False):
    """Independent rational return-matrix responses. p rows are (w,c,z[,g] or [,d,w2,c2])."""
    w, c, z, *extra = np.asarray(p).T[:, :, None]
    delta = x if locked else x - z
    if family == "neighbor":
        d, v, b = extra
        # Matrix determinant lemma for the two modes' rank-one radiative damping.
        p1 = w * (1 + c) / 2 + 1j * delta
        p2 = v * (1 + b) / 2 + 1j * (delta - d)
        prod = p1 * p2
        cross = 0.5 * (w * (1 - c) * p2 + v * (1 - b) * p1)
        return (prod - cross) / (prod + cross)
    a = np.exp(-w * (1 + c) / 2)
    t = np.exp(-w * (1 - c) / 2)
    r = a * np.exp(-1j * delta)
    if family == "single":
        return (t - r) / (1 - t * r)
    t0 = np.cos(extra[0])
    return (t * (1 + r * r) - (1 + t * t) * r * t0) / (
        1 + t * t * r * r - 2 * t * r * t0
    )


def actual(m):
    p = [m["width"], m["contrast"], m["center"]]
    if m["kind"] == "split":
        p.append(m["g"])
    elif m["kind"] == "neighbor":
        p.extend([m["offset"], m["width2"], m["contrast2"]])
    return p


def limits(family):
    bounds = [(0.005, 0.10), (-0.8, 0.8), (-0.15, 0.15)]
    if family == "split":
        bounds.append((0.0002, 0.135))
    if family == "neighbor":
        bounds.extend([(-0.24, 0.24), (0.01, 0.075), (-0.8, 0.8)])
    return np.array(bounds).T


def clip(family, values):
    lo, hi = limits(family)
    v = np.clip(values, lo, hi)
    if family == "split":
        v[:, 3] = np.maximum(v[:, 3], 0.04 * v[:, 0])
    if family == "neighbor":
        d = v[:, 3]
        v[:, 3] = np.where(d < 0, np.minimum(d, -0.02), np.maximum(d, 0.02))
    return v


def seeds(m, family):
    w, c, z = m["width"], m["contrast"], m["center"]
    delta = m["offset"] if m["kind"] == "neighbor" else 0.0
    middle = z + delta / 2
    v = m["width2"] if delta else w
    gap = m["g"] or abs(delta) / 2
    if family == "single":
        p = [[w, c, z], [w + gap, np.sign(c) * 0.35, middle]]
        if delta:
            p.append([v, m["contrast2"], z + delta])
    elif family == "split":
        p = [
            [w, c, z, 0.04 * w],
            [0.5 * (w + v), c, middle, max(0.01, gap)],
            [0.5 * (w + v), -c, middle, max(0.01, gap)],
        ]
    else:
        # Symmetric equal-pole starting point and an asymmetric, weak second resonance.
        shift = max(0.01, np.hypot(gap, 0.25 * w * (1 - c)))
        b = (1 + c) * 0.5
        p = [
            [w, b, middle - shift, 2 * shift, w, b],
            [w, b, middle + shift, -2 * shift, w, b],
            [w, c, z, 0.16 if z > 0 else -0.16, 0.013, 0.74],
        ]
    return clip(family, np.array(p, float))


@lru_cache(None)
def quadrature(res, response):
    if response == "boxcar":
        return np.linspace(-0.45, 0.45, 10) * res, np.full(10, 0.1)
    # Fixed trapezoid grid for search only; exact instrument cell weights for final distances.
    u = np.arange(-4, 5)
    q = np.exp(-0.5 * u * u)
    return u * res / np.sqrt(8 * np.log(2)), q / q.sum()


@lru_cache(None)
def kernel(width, response, external):
    if response == "boxcar":
        r = width * 0.5 / STEP
        x = np.arange(-int(np.ceil(r)), 1 + int(np.ceil(r)))
        k = np.clip(np.minimum(x + 0.5, r) - np.maximum(x - 0.5, -r), 0, None)
    else:
        s = width / (STEP * np.sqrt(8 * np.log(2)))
        r = int(np.ceil(5 * s)) if external else int(5 * s + 0.5)
        x = np.arange(-r, r + 1)
        k = np.exp(-0.5 * (x / s) ** 2)
    return k / k.sum()


def add_field(family, p, powers, m):
    if m["phase"] == "none":
        return powers
    z = transfer(family, p, 0.0, True) / m["field_sigma"]
    if m["phase"] == "unknown":
        return np.hstack([powers, abs(z)])
    return np.hstack([powers, z.real, z.imag])


def amplitudes(m, x):
    return (m["gain"] + m["slope"] * x) / np.hypot(m["sigma"], m["lsb"] / np.sqrt(12))


def exact(family, p, x, m):
    # Recompute the instrument response from independent equations on the dense auxiliary grid.
    k = kernel(m["resolution"], m["response"], m["ood"] == "external")
    raw = abs(transfer(family, p, GRID)) ** 2
    idx = np.rint(x / STEP).astype(int) + len(GRID) // 2
    power = np.array([np.convolve(r, k, "same")[idx] for r in raw])
    return add_field(family, p, power * amplitudes(m, x), m)


def project(family, x, m):
    """Batched projected Levenberg steps with numerical derivatives and physical starts."""
    starts = seeds(m, family)
    if m["kind"] == "single" and m["phase"] in ("none", "unknown"):
        starts = np.vstack([starts, seeds(dict(m, contrast=-m["contrast"]), family)])
    p = starts.copy()
    nodes, weights = quadrature(m["resolution"], m["response"])
    # Dense controls get a deterministic coarse search; validation always uses every purchased point.
    xx = x[:: max(1, len(x) // 125)]
    xxn = (xx[:, None] + nodes).ravel()
    base = amplitudes(m, xx)

    def model(kind, pars):
        y = abs(transfer(kind, pars, xxn)) ** 2
        q = y.reshape(len(pars), -1, len(nodes)) @ weights
        return add_field(kind, pars, q * base, m)

    expected = model(m["kind"], np.array([actual(m)]))

    def residual(pars):
        return model(family, pars) - expected

    n, k = p.shape
    delta = np.array([1e-7, 1e-6, 1e-7, 1e-7, 1e-7, 1e-6])[:k]
    damping = np.full(n, 0.01)
    r = residual(p)
    for _ in range(10):
        shifted = p[:, None, :] + np.diag(delta)
        jac = (
            residual(shifted.reshape(-1, k)).reshape(n, k, -1) - r[:, None, :]
        ) / delta[None, :, None]
        gram = jac @ jac.transpose(0, 2, 1)
        gram[:, np.arange(k), np.arange(k)] *= 1 + damping[:, None]
        step = np.linalg.solve(gram + np.eye(k) * 1.0e-6, jac @ r[:, :, None])[:, :, 0]
        trial = clip(family, p - step)
        err = residual(trial)
        improved = np.sum(err**2, axis=1) < np.sum(r**2, axis=1)
        p[improved] = trial[improved]
        r[improved] = err[improved]
        damping = np.where(improved, np.maximum(1e-6, damping * 0.4), damping * 6)
    return np.concatenate([p, starts])


def measured(obs):
    s = np.hypot(obs["sigma"], obs["lsb"] / np.sqrt(12))
    vec = np.array(obs["y"]) / s
    if obs["phase"] == "none":
        return vec
    v = complex(*obs["field"]) / obs["field_sigma"]
    if obs["phase"] == "unknown":
        return np.r_[vec, abs(v)]
    if obs["phase"] == "shared":
        v /= complex(*obs["reference"])
    return np.r_[vec, v.real, v.imag]


def alternatives(m, obs):
    # Swapped single-mode devices have exactly the same observable distribution.
    if m["kind"] == "single" and m["phase"] in ("none", "unknown"):
        m = dict(m, contrast=abs(m["contrast"]))
    x = np.array(obs["x"])
    truth = exact(m["kind"], np.array([actual(m)]), x, m)[0]
    noise = measured(obs) - truth
    distances = {}
    likelihood = {}
    support = []
    for family in KINDS:
        if family == m["kind"]:
            dist = llr = 0.0
        else:
            fitted = project(family, x, m)
            residuals = exact(family, fitted, x, m) - truth
            sq = np.sum(residuals**2, axis=1)
            k = int(np.argmin(sq))
            dist = float(np.sqrt(sq[k]))
            llr = float(0.5 * sq[k] - np.dot(noise, residuals[k]))
        distances[family] = dist
        likelihood[family] = llr
        if dist < CLEAR or llr < LOG_ODDS:
            support.append(family)
    close = [f for f in support if distances[f] <= CLOSE]
    evidence = (
        "identified"
        if len(support) == 1
        else "ambiguous"
        if len(close) > 1
        else "insufficient"
    )
    adequate = (
        "yes" if "single" in close else "unknown" if "single" in support else "no"
    )
    return support, evidence, adequate, distances, likelihood


def pair(y, z, res):
    minima = find_peaks(-y, prominence=0.025)[0]
    left, right = minima[X[minima] < z], minima[X[minima] > z]
    if not len(left) or not len(right):
        return None
    a, b = left[-1], right[0]
    if X[b] - X[a] <= res or max(y[a : b + 1]) - max(y[a], y[b]) < 0.025:
        return None
    return [float(X[a]), float(X[b])]


def branch(m, obs):
    if m["kind"] != "single":
        return None, False
    direction = "under" if m["under"] else "over"
    if obs["phase"] not in ("known", "shared"):
        return direction, False
    amp = abs(np.sinh(m["width"] * m["contrast"] / 2) / np.sinh(m["width"] / 2))
    z = complex(*obs["field"])
    if obs["phase"] == "shared":
        z /= complex(*obs["reference"])
    noise = obs["field_sigma"]
    return direction, bool(
        2 * amp / noise >= CLEAR and abs(2 * amp * z.real / noise**2) >= LOG_ODDS
    )


def assess(frame, obs):
    m = frame.metadata
    shape = morphology(obs["x"], obs["y"])["two_valleys"]
    centers = None
    if m["kind"] == "split" and pair(frame.ideal, m["center"], 0.0):
        centers = pair(frame.clean, m["center"], m["resolution"])
    visible = False
    if centers and shape:
        proof = dict(
            centers_mhz=centers,
            registration_tolerance_mhz=min(0.012, 0.21 * (centers[1] - centers[0])),
        )
        visible = visible_pair(
            dict(x=obs["x"], values=obs["y"]), proof, 0.32, m["resolution"]
        )
    support, evidence, adequate, distances, ratios = alternatives(m, obs)
    direction, sufficient = branch(m, obs)
    follow = []
    if direction and not sufficient:
        follow.append("locked_quadrature_or_common_reference")
    if len(support) > 1:
        follow.append("registered_reflection_or_transverse_mode_port")
    if not shape:
        follow.append("higher_resolution_dense_sweep")
    held = frame.held_field
    return dict(
        kind=m["kind"],
        shape=shape,
        visible=bool(visible),
        eligible=centers is not None,
        support=support,
        evidence=evidence,
        adequate=adequate,
        direction=direction,
        sufficient=sufficient,
        width=m["width"],
        center=m["center"],
        power=frame.validation.tolist(),
        complex=np.column_stack([held.real, held.imag]).tolist()
        if direction and obs["phase"] in ("shared", "known")
        else None,
        extra=",".join(follow) or "independent_repeat",
        distance=distances,
        log_odds=ratios,
    )
