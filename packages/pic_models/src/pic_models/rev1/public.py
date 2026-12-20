"""Participant-visible threshold and three stage interface. No latent data."""

from functools import lru_cache
from scipy.stats import chi2
from ..r3.io import need

ALPHA = 0.05
NMAX = 64
PAD = 1.0e-7


@lru_cache
def threshold(n):
    need(0 <= n <= NMAX, "N")
    if not n:
        return (0.0, 0.0)
    q = float(chi2.ppf(1 - ALPHA / (4 * NMAX), n))
    return q - PAD, q + PAD
