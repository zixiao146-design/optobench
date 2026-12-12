"""Order-statistic diagnostics on measured powers. Only readable points enter a decision."""

import hashlib

import numpy as np
from scipy.signal import find_peaks

from evaluations.microring_real_chips.observations import morphology
from .sampling import permitted, select


def pair(x, p, multiplier=1.0):
    """Independent transcription of R1 with peak locations and intermediate geometry."""
    edge = p[np.abs(x) >= 0.255]
    if len(x) < 12 or edge.size < 4:
        return None, None, 0
    sigma = multiplier * max(
        1e-8, 1.4826 * float(np.median(np.abs(edge - np.median(edge))))
    )
    candidates = find_peaks(-p, distance=3, prominence=5 * sigma)[0]
    eligible = []
    for a, b in zip(candidates[:-1], candidates[1:]):
        segment = slice(a, b + 1)
        rise = np.max(p[segment]) - max(p[a], p[b])
        gap = np.diff(x[segment]).max()
        if b - a >= 3 and rise > 5 * sigma and gap < 0.65 * (x[b] - x[a]):
            eligible.append((int(a), int(b), float(rise), float(gap)))
    strongest = max(eligible, key=lambda q: min(1 - p[q[0]], 1 - p[q[1]]), default=None)
    return strongest, sigma, len(eligible)


def linewidth(f, p, low):
    # Interpolate crossings only. Follow the connected half-depth dip containing the observed minimum.
    edge = p[np.abs(f) >= 0.255]
    if len(edge) < 4:
        return None
    limit = (np.median(edge) + p[low]) * 0.5
    left = np.flatnonzero(p[:low] > limit)
    right = np.flatnonzero(p[low + 1 :] > limit)
    if not len(left) or not len(right):
        return None

    def cross(a, b):
        return f[a] + (limit - p[a]) * (f[b] - f[a]) / (p[b] - p[a])

    i = int(left[-1])
    j = int(right[0] + low + 1)
    return float(cross(j - 1, j) - cross(i, i + 1))


def features(x, p, half):
    best, sigma, count = pair(x, p)
    seen = None if sigma is None else best is not None
    original = morphology(x, p)
    if original["two_valleys"] is not seen:
        raise ValueError("R1 morphology disagreement")
    low = int(np.argmin(p))
    d = half / 0.32
    spacing = float(np.median(np.diff(x)) * d)
    w = linewidth(x, p, low)
    result = dict(
        two_valleys=seen,
        pair_count=count if seen is not None else None,
        trough_mhz=float(x[low] * d),
        power_min=float(p[low]),
        wing_sigma=sigma,
        width_mhz=None if w is None else w * d,
        spacing_mhz=spacing,
        spacing_width_ratio=None if not w else spacing / (w * d),
        left_mhz=None,
        right_mhz=None,
        separation_mhz=None,
        rise_power=None,
        rise_sigma=None,
        peak_gap_fraction=None,
        max_gap_mhz=None,
    )
    if best is not None:
        a, b, rise, gap = best
        sep = float(x[b] - x[a])
        if original["separation_x"] != sep:
            raise ValueError("R1 pair mismatch")
        result.update(
            left_mhz=float(x[a] * d),
            right_mhz=float(x[b] * d),
            separation_mhz=sep * d,
            rise_power=rise,
            rise_sigma=rise / sigma,
            peak_gap_fraction=gap / sep,
            max_gap_mhz=gap * d,
        )
    return result


def q_diagnostic(p):
    """Report an empirical increment only where most unique gaps are multiples of it."""
    distinct = np.unique(p)
    if len(distinct) < 4:
        return len(distinct), None, None
    gaps = np.diff(distinct)
    smallest = float(gaps.min())
    # Roundoff-size gaps generate huge gap ratios that look spuriously integral.
    if smallest <= 64 * np.spacing(np.max(np.abs(distinct))):
        return len(distinct), smallest, None
    ratios = gaps / smallest
    support = np.mean(np.abs(ratios - np.rint(ratios)) < 0.0001)
    return (
        len(distinct),
        smallest,
        smallest if support >= 0.95 and len(distinct) < 0.97 * len(p) else None,
    )


def sensitivity(win, idx, baseline, observed_increment):
    """M0 counterfactuals are tied to the same exposure, not additional independent devices."""
    x, raw = win["x"], win["p"]
    q = x[idx]
    v = raw[idx] / win["scale"]
    legal = permitted(x)
    rank = np.searchsorted(legal, idx)
    rng = np.random.default_rng(
        int.from_bytes(hashlib.sha256(win["id"].encode()).digest()[:8], "big")
    )
    stats = {}
    points = []
    expected = baseline["two_valleys"]

    def trial(test, xx, pp, sigma_factor=1.0):
        selected, sigma, _ = pair(xx, pp, sigma_factor)
        answer = None if sigma is None else selected is not None
        changed = (
            None if answer is None or expected is None else int(answer != expected)
        )
        bucket = stats.setdefault(test, [0, 0, 0])
        bucket[0] += changed or 0
        bucket[1] += int(changed is not None)
        bucket[2] += 1
        return answer, changed

    for i in range(len(q)):
        answer, changed = trial("loo", np.delete(q, i), np.delete(v, i))
        points.append(
            dict(
                id=win["id"],
                index=i,
                offset_mhz=q[i] * win["half"] / 0.32,
                power=v[i],
                two_valleys=answer,
                flip=changed,
            )
        )
        for direction in (-1, 1):
            k = rank[i] + direction
            if (
                0 <= k < len(legal)
                and legal[k] not in idx
                and abs(legal[k] - idx[i]) == 1
            ):
                updated = idx.copy()
                updated[i] = legal[k]
                trial("adjacent", x[updated], raw[updated] / win["scale"])
    # Keep the endpoints fixed, offset interior ranks by a quarter grid-cell both ways.
    for sign in (-1, 1):
        change = max(1, round(0.25 * (len(legal) - 1) / (len(idx) - 1)))
        if np.min(np.diff(rank)) > change:
            choices = legal[np.r_[rank[0], rank[1:-1] + sign * change, rank[-1]]]
            trial("grid", x[choices], raw[choices] / win["scale"])
        # Centre stress uses a common interior aperture in the frozen parent window; no extrapolation.
        step = float(np.median(np.diff(x)))
        for size in (1, 3):
            shift = size * sign * step
            local = x - shift
            subset = np.flatnonzero(abs(local) <= 0.32)
            sel = subset[select(local[subset], raw[subset], "M0", 49)]
            trial("center", local[sel], raw[sel] / win["scale"])
    local_step = np.minimum(np.r_[np.inf, np.diff(q)], np.r_[np.diff(q), np.inf])
    amplitude = observed_increment if observed_increment else 0.001
    for _ in range(12):
        jitter = rng.uniform(-0.25, 0.25, len(q)) * np.minimum(
            local_step, np.median(np.diff(x))
        )
        trial("axis", q + jitter, v)
        missing = rng.choice(len(q), size=3, replace=False)
        trial("random_missing", np.delete(q, missing), np.delete(v, missing))
        trial("quantization", q, v + amplitude * rng.uniform(-0.5, 0.5, len(q)))
        trial(
            "noise",
            q,
            v + max(0.001, baseline["wing_sigma"] or 0) * rng.normal(0, 0.25, len(q)),
        )
    for multiple in (2, 4):
        trial("coarsen", q, np.rint(v / (multiple * amplitude)) * multiple * amplitude)
    for factor in (0.75, 1.25):
        trial("wings", q, v, factor)
    for start in range(len(q) - 2):
        trial(
            "block_missing",
            np.delete(q, slice(start, start + 3)),
            np.delete(v, slice(start, start + 3)),
        )
    for name in ("adjacent", "grid"):
        stats.setdefault(name, [0, 0, 0])
    return stats, points
