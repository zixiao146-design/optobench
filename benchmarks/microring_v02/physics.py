"""Discrete one-round-trip models and separately expanded judge identities."""

import itertools
import numpy as np

from .common import CONFIG


def wrap(angle):
    return (np.asarray(angle) + np.pi) % (2 * np.pi) - np.pi


def single(a, t, x):
    z = np.exp(-1j * np.asarray(x))
    return (t - a * z) / (1 - a * t * z)


def field(a, t, x, split=0, center=0):
    x = np.asarray(x) - center
    return (single(a, t, x - split) + single(a, t, x + split)) / 2 if split else single(a, t, x)


def judge_field(a, t, x, split=0, center=0):
    """Expand the return-matrix inverse, without evaluating the two eigenfields."""
    x = np.asarray(x) - center
    r = a * (np.cos(x) - 1j * np.sin(x))
    c = np.cos(split)
    return t - (1 - t * t) * (r * c - t * r * r) / (1 - 2 * t * r * c + t * t * r * r)


def judge_power(a, t, x):
    cosine = np.cos(x)
    return (a*a + t*t - 2*a*t*cosine) / (1 + a*a*t*t - 2*a*t*cosine)


def coef(width, contrast):
    return np.exp(-width * (1 + contrast) / 2), np.exp(-width * (1 - contrast) / 2)


def regression():
    x = np.linspace(-np.pi, np.pi, 2001)
    maximum = 0.0
    passive = 0.0
    identity = 0.0
    for a, t, shift in itertools.product([.7, .93, .98], [.85, .96, .997], [0., .02, .09]):
        expected = field(a, t, x, shift)
        reverse = (single(a, t, x-shift) - single(a, t, x+shift)) / 2
        passive = max(passive, float(np.max(abs(expected)**2 + abs(reverse)**2)))
        identity = max(identity, float(np.max(abs(expected-judge_field(a,t,x,shift)))))
        if shift == 0:
            maximum = max(maximum, float(np.max(abs(abs(expected)**2 - abs(single(t,a,x))**2))))
            assert np.max(abs(abs(expected)**2 - judge_power(a, t, x))) < 1e-12
    assert identity < 1e-11 and maximum < 1e-12 and passive <= 1 + 1e-12
    return {"max_swapped_power_diff": maximum, "max_independent_field_diff": identity,
            "max_forward_plus_backward_power": passive, "grid_points": len(x)}


def sampling():
    blocks = CONFIG["holdout_blocks_rad"]
    guard = CONFIG["block_guard_rad"]
    hold = np.concatenate([np.linspace(lo, hi, 9) for lo, hi in blocks])

    def allowed(xx):
        return [float(round(x, 6)) for x in xx if all(x < lo-guard or x > hi+guard for lo, hi in blocks)]

    coarse = allowed(np.arange(-.324, .325, .012))
    detail = [x for x in allowed(np.arange(-.30, .301, .004)) if x not in coarse]
    near = allowed([-.024, -.016, -.008, .008, .016, .024])
    wing = allowed([-.134, -.11, -.085, .087, .108, .126])
    return coarse, {"power_detail": detail, "phase_near": near, "phase_wing": wing,
                    "reference": [-.32,.32]}, hold.round(6).tolist()
