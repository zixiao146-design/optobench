"""R2 selectors see the frequency grid. Only M4 queries the pilot powers."""

import numpy as np

from benchmarks.microring_v02.measurements import evenly, roles

BUDGETS = (25, 49, 97, 193, 385)


def permitted(x):
    guard = max(0.018, 2.1 * np.median(np.diff(x)))
    return roles(x, guard)[0]


def quantiles(x, count, density):
    """Quantile grid with endpoint inclusion and exactly count distinct native readings."""
    mid = (x[1:] + x[:-1]) * 0.5
    mass = np.cumsum(np.r_[0.0, np.diff(x) * density(mid)])
    preferred = np.interp(np.linspace(0, mass[-1], count), mass, np.arange(len(x)))
    rank = np.arange(count)
    slack = np.clip(np.rint(preferred).astype(int) - rank, 0, len(x) - count)
    return rank + np.maximum.accumulate(slack)


def adaptive(x, powers, n):
    # The pilot belongs to the bill. Rank remaining quantiles by integrated dip mass.
    pilot = quantiles(x, (n + 1) // 2, lambda u: np.ones_like(u))
    measured = np.asarray(powers[pilot])
    baseline = np.quantile(measured, 0.85)
    deficit = np.clip((baseline - measured) / max(abs(baseline), 1e-8), 0.0, 1.0)

    def density(u):
        return 1 + 25 * np.clip(np.interp(u, x[pilot], deficit), 0.0, 1.0) ** 1.4

    free = np.ones(len(x), dtype=bool)
    free[pilot] = False
    candidates = np.flatnonzero(free)
    extra = quantiles(x[candidates], n - len(pilot), density)
    return np.sort(np.concatenate((pilot, candidates[extra])))


def select(x, y, method, n):
    """x is sorted, normalized to ±0.32. M6 repeats M1 on a registered second frame."""
    if method == "M7" and n is None:
        return np.arange(len(x))
    if method == "M0" and n == 49:
        return evenly(permitted(x), 49)
    if method == "M5":
        allowed = permitted(x)
        if n is None:
            return allowed
        if len(allowed) < n:
            raise ValueError("insufficient points outside R1 masks")
        return evenly(allowed, n)
    if n is None or n < 5 or len(x) < n:
        raise ValueError("insufficient native points")
    if method in ("M1", "M6"):
        return quantiles(x, n, lambda u: np.ones_like(u))
    if method == "M2":
        return quantiles(x, n, lambda u: 1 + 4 * np.exp(-0.5 * (u / 0.068) ** 2))
    if method == "M3":
        return quantiles(x, n, lambda u: 1 + 2 * (abs(u) < 0.16) + 2 * (abs(u) < 0.048))
    if method == "M4":
        return adaptive(x, y, n)
    raise ValueError(f"unsupported design {method}/{n}")
