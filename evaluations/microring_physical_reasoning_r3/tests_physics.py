"""Analytic and metamorphic checks on synthetic development controls only."""

import json
from collections import Counter
from unittest import TestCase

import numpy as np

from .common import DEV_SEED
from . import physics as p, judge as j
from evaluations.microring_observability_r2 import simulation as r2
from evaluations.microring_observability_r2.sampling import select


def ambiguity_check():
    """Compare calibrated mean powers of counterfactual twins; do not score the unobserved twin."""
    distances = []
    outcomes = Counter()
    for i in range(120):
        frame = p.generate(DEV_SEED, i, ood="equivalent")
        m = frame.metadata
        other = p.counterpart(m)
        g = j.assess(frame, p.observe(frame))
        outcomes[g["kind"], tuple(g["support"]), g["evidence"]] += 1
        per_grid = []
        for axis in (p.X[p.selected(frame, "M1-49")], p.TEST, p.X):
            first, second = [
                j.exact(a["kind"], np.array([j.actual(a)]), axis, a)[0]
                for a in (m, other)
            ]
            per_grid.append(float(np.linalg.norm(first - second)))
        distances.append(per_grid)
    return outcomes, np.percentile(distances, [0, 50, 100], axis=0)


class TestPhysics(TestCase):
    def test_independent_solvers_and_passivity(self):
        x = np.linspace(-0.35, 0.35, 2001)
        for family in j.KINDS:
            for c in (-0.55, 0.3):
                g = 0.05 if family == "split" else 0.0
                m = dict(
                    kind=family,
                    width=0.031,
                    contrast=c,
                    center=0.01,
                    g=g,
                    offset=0.07,
                    width2=0.021,
                    contrast2=-0.35,
                )
                h = p.field(x - m["center"], *p.arguments(m))
                np.testing.assert_allclose(
                    h,
                    p.external_field(x - m["center"], *p.arguments(m)),
                    rtol=0,
                    atol=1.0e-11,
                )
                np.testing.assert_allclose(
                    h,
                    j.transfer(family, np.array([j.actual(m)]), x)[0],
                    rtol=0,
                    atol=1.0e-11,
                )
                self.assertLessEqual(max(abs(h)), 1.0 + 1.0e-11)
        # Rank-one coupling agrees with solving the driven two-mode system directly.
        e = np.array([0.011, 0.004])
        u = np.array([0.019, 0.013])
        a = np.sqrt(e)
        h = p.field(x, "neighbor", 0.03, 0.008 / 0.03, 0.0, 0.05, 0.017, 0.009 / 0.017)
        for q, r in zip(x[::100], h[::100], strict=True):
            mat = np.diag(u + 1j * (q - np.array([0.0, 0.05]))) + np.outer(a, a)
            self.assertAlmostEqual(
                abs(1 - 2 * a @ np.linalg.solve(mat, a) - r), 0, places=12
            )
        np.testing.assert_allclose(
            p.field(x, "split", 0.04, 0.2, 0),
            p.field(x, "single", 0.04, 0.2),
            atol=1.0e-13,
        )
        t = p.field(x, "single", 0.04, 0.4)
        twin = p.field(x, "single", 0.04, -0.4)
        np.testing.assert_allclose(abs(t) ** 2, abs(twin) ** 2, rtol=0, atol=1.0e-12)
        self.assertAlmostEqual(t[len(x) // 2].real, -twin[len(x) // 2].real, places=12)

    def test_quotas_and_instrument(self):
        np.testing.assert_array_equal(p.X, r2.X)
        np.testing.assert_array_equal(p.TEST, r2.TEST)
        self.assertGreater(np.min(abs(p.X[:, None] - p.TEST)), 0.00031249)
        for mode in (None, "instrument", "parameter", "external"):
            classes = Counter()
            channels = Counter()
            for i in range(40):
                frame = p.generate(DEV_SEED, i, ood=mode)
                m = frame.metadata
                classes[m["kind"]] += 1
                channels[m["phase"]] += 1
                mean = j.exact(m["kind"], np.array([j.actual(m)]), p.X, m)[
                    0, : len(p.X)
                ]
                mean *= np.hypot(m["sigma"], m["lsb"] / np.sqrt(12))
                np.testing.assert_allclose(mean, frame.clean, rtol=0, atol=3.0e-11)
            self.assertEqual(classes, dict(single=15, split=15, neighbor=10))
            self.assertEqual(channels, dict.fromkeys(p.PHASES, 10))

    def test_cost_no_hidden_use(self):
        f = p.generate(DEV_SEED, 1)
        for scheme in p.SCHEMES:
            obs = p.observe(f, scheme)
            bill = p.cost(f, scheme)
            n = int(scheme.split("-")[1])
            self.assertEqual(len(set(obs["x"])), n)
            self.assertEqual(bill["diagnostic"], n)
            self.assertEqual(bill["monitor"], 16 if scheme == "M0-49" else 0)
            self.assertEqual(bill["unique"], 63 if scheme == "M0-49" else n)
            self.assertEqual(
                set(obs),
                {
                    "x",
                    "y",
                    "resolution",
                    "response",
                    "sigma",
                    "lsb",
                    "phase",
                    "field",
                    "reference",
                    "field_sigma",
                    "field_x",
                },
            )
            before = f.observed.copy()
            f.observed[~np.isin(p.X, obs["x"])] = np.nan
            self.assertEqual(p.observe(f, scheme), obs)
            f.observed[:] = before
        # M4 reads only the pilot during selection.
        pilot = select(p.X, None, "M1", 25)
        chosen = p.selected(f, "M4-49")
        f.observed[~np.isin(np.arange(len(p.X)), pilot)] = np.nan
        np.testing.assert_array_equal(p.selected(f, "M4-49"), chosen)

    def test_swap_invariance_and_calibration(self):
        def twin(phase, c):
            m = dict(
                p.generate(DEV_SEED, 48).metadata, phase=phase, contrast=c, under=c > 0
            )
            return p.render(
                m,
                np.random.default_rng(632),
                np.random.default_rng(64),
                m["sigma"],
                m["field_sigma"],
            )

        for phase in p.PHASES:
            plus, minus = [twin(phase, c) for c in (0.35, -0.35)]
            for scheme in p.SCHEMES:
                left, right = p.observe(plus, scheme), p.observe(minus, scheme)
                self.assertEqual(left["y"], right["y"])
                if phase in ("none", "unknown"):
                    self.assertEqual(left, right)
                    self.assertEqual(
                        j.alternatives(plus.metadata, left),
                        j.alternatives(minus.metadata, right),
                    )
                else:
                    self.assertNotEqual(left, right)
                self.assertEqual(
                    j.branch(plus.metadata, left),
                    ("under", phase in ("known", "shared")),
                )
                self.assertEqual(
                    j.branch(minus.metadata, right),
                    ("over", phase in ("known", "shared")),
                )
        small = twin("shared", 0.01)
        self.assertFalse(j.branch(small.metadata, p.observe(small))[1])

    def test_same_device_stresses_and_independent_scan(self):
        base = p.generate(DEV_SEED, 6)
        for v in (
            p.generate(DEV_SEED, 6, repeat=1),
            p.generate(DEV_SEED, 6, noise_scale=1.1),
        ):
            np.testing.assert_array_equal(v.clean, base.clean)
            np.testing.assert_array_equal(v.validation, base.validation)
            np.testing.assert_array_equal(v.held_field, base.held_field)
            self.assertTrue(np.any(v.observed != base.observed))
        f = p.generate(DEV_SEED, 1)
        o = p.observe(f)
        verdict = j.assess(f, o)
        f.validation[:] = 0
        f.held_field[:] = 0
        changed = j.assess(f, o)
        for k in verdict.keys() - {"power", "complex"}:
            self.assertEqual(verdict[k], changed[k])

    def test_bridge_and_serialization(self):
        paired = Counter()
        for i in range(40):
            frame = p.generate(DEV_SEED, i)
            gold = [j.assess(frame, p.observe(frame, s)) for s in ("M0-49", "M1-49")]
            json.dumps(gold, allow_nan=False)
            if gold[0]["eligible"]:
                paired[tuple(g["visible"] for g in gold)] += 1
        self.assertGreater(paired[True, True], 0)
        self.assertGreater(paired[False, True], 0)

    def test_near_degenerate_counterexample(self):
        outcomes, summary = ambiguity_check()
        self.assertEqual(
            outcomes,
            Counter(
                {
                    (k, ("split", "neighbor"), "ambiguous"): 60
                    for k in ("split", "neighbor")
                }
            ),
        )
        self.assertLess(summary[2, 0], j.CLOSE)
        self.assertLess(summary[2, 1], j.CLOSE)


if __name__ == "__main__":
    counts, summary = ambiguity_check()
    print(counts)
    print("M1-49, 97 staggered, M7. Min/median/max distances")
    print(summary)
