"""Primary tests fixed before either formal evaluation. All inputs are arrays in matched group order."""

import numpy as np
from scipy.stats import beta, binomtest
from .common import require

N_BOOT = 10000
SEED = 558842
FAMILY = ("bridge_q", "bridge_interaction", "evidence_echo", "tool_rule")


def interval(k, n):
    if not n:
        return None
    return [
        float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0,
        float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0,
    ]


def paired(values, primary=False):
    d = np.asarray(values, float)
    n = len(d)
    require(n and np.isfinite(d).all(), "empty/nonfinite primary contrast")
    rng = np.random.default_rng(SEED)
    # Draw complete devices. Aggregate identical differences for discrete outcomes.
    level, count = np.unique(d, return_counts=True)
    if len(level) < 32:
        samples = rng.multinomial(n, count / n, size=N_BOOT) @ level / n
    else:
        samples = np.concatenate(
            [rng.choice(d, (200, n)).mean(1) for _ in range(N_BOOT // 200)]
        )

    def ci(tail):
        return np.quantile(samples, [tail, 1 - tail]).tolist()

    pos, neg = int((d > 0).sum()), int((d < 0).sum())
    out = dict(
        n=n,
        delta=float(d.mean()),
        positive=pos,
        negative=neg,
        equal=n - pos - neg,
        ci95=ci(0.025),
    )
    if set(level).issubset({-1.0, 0.0, 1.0}):
        out["discordant_p"] = binomtest(pos, pos + neg).pvalue if pos + neg else 1.0
    if primary:
        out["simultaneous"] = ci(0.025 / len(FAMILY))
        lo, hi = out["simultaneous"]
        out["excludes_zero"] = bool(lo > 0 or hi < 0)
    return out


def tests(q0, q1, r0, r1, eligible, c, e, d, b6):
    """Bridge outcomes are mismatch alarms. The three-family outcome is mechanism_ok."""
    q0, q1, r0, r1, c, e, d, b6 = map(
        lambda x: np.asarray(x, dtype=int), (q0, q1, r0, r1, c, e, d, b6)
    )
    keep = np.asarray(eligible, bool)
    require(
        all(a.shape == keep.shape for a in (q0, q1, r0, r1, c, e, d, b6)),
        "unpaired arms",
    )
    dq = (q1 - q0)[keep]
    dr = (r1 - r0)[keep]
    effects = dict(
        bridge_q=dq,
        bridge_interaction=dq - dr,
        evidence_echo=c - e,
        tool_rule=d - b6,
        bridge_rule=dr,
        observation=(dq + dr) / 2,
        terminal=((q0 + q1 - r0 - r1) / 2)[keep],
    )
    return {k: paired(v, k in FAMILY) for k, v in effects.items()}


def forced(rows, fraction=0.5):
    def order(r):
        return (not int(r["valid"]), -abs(float(r["p"] or 0.5) - 0.5), r["group"])

    selected = sorted(rows, key=order)[: int(len(rows) * fraction)]

    def bad(r):
        choice = "under" if float(r["p"] or 0.5) >= 0.5 else "over"
        return (
            not int(r["valid"]) or not int(r["sufficient"]) or r["direction"] != choice
        )

    return sum(bad(r) for r in selected), len(selected)
