"""Invariants of the R2 protocol, requiring no private data or sealed seed."""

import unittest

import numpy as np

from evaluations.microring_real_chips.observations import observation
from .experiment import controls, fixed
from .matrix import SEEDS
from .reader import direction
from .refit import response
from .sampling import BUDGETS, permitted, quantiles, select
from .simulation import TEST, X, checks, generate


class InformationBoundary(unittest.TestCase):
    def test_physics_and_coordinates(self):
        self.assertLess(checks()["max_independent_field_diff"], 1e-11)
        self.assertGreater(np.min(abs(X[:, None] - TEST)), 0.00031)
        self.assertEqual(len(permitted(X)), 514)

    def test_cost_mask_and_exact_opening(self):
        y = generate(SEEDS["development"], 1).observed
        old, _ = observation(X, y, 0.32)
        np.testing.assert_allclose(
            X[fixed("M0", 49)], old["start"]["initial"]["x"], rtol=0, atol=1e-15
        )
        np.testing.assert_array_equal(fixed("M5", 49), fixed("M0", 49))
        for n in BUDGETS:
            for m in ("M1", "M2", "M3", "M4", "M5", "M6"):
                idx = select(X, y, m, n)
                self.assertEqual(len(np.unique(idx)), n)
                self.assertTrue(np.all(np.diff(idx) > 0))
            np.testing.assert_array_equal(fixed("M1", n), fixed("M6", n))
            self.assertTrue(set(fixed("M5", n)) <= set(permitted(X)))

    def test_adaptive_reads_only_paid_pilot(self):
        for n in BUDGETS:
            pilot = quantiles(X, (n + 1) // 2, lambda u: np.ones_like(u))
            y = generate(SEEDS["pilot"], 9).observed

            class Meter:
                def __getitem__(self, index):
                    np.testing.assert_array_equal(index, pilot)
                    return y[index]

            measured = select(X, Meter(), "M4", n)
            self.assertTrue(set(pilot) <= set(measured))
            np.testing.assert_array_equal(measured, select(X, y, "M4", n))

    def test_power_and_reference_ambiguity(self):
        self.assertEqual(direction(1, False), (0, 0.5))
        for i in (1, 4, 5):
            info = generate(SEEDS["pilot"], i).metadata
            self.assertLess(info["swap_error"], 1e-12)
            stats = controls(info)
            for method in ("power", "unknown", "independent"):
                self.assertEqual(stats[method + "_cover"], 0)
                self.assertEqual(stats[method + "_brier"], 0.25)

    def test_refit_jacobian(self):
        x = X[::29]
        for size in (5, 6):
            p = np.array([0.059, -0.21, 0.011, 1.0, -0.07, 0.052][:size])
            _, jac = response(p, x, 0.0125)
            for j, step in enumerate(np.eye(size) * 1e-7):
                diff = (
                    response(p + step, x, 0.0125)[0] - response(p - step, x, 0.0125)[0]
                ) / 2e-7
                np.testing.assert_allclose(jac[:, j], diff, rtol=1e-6, atol=1e-7)


if __name__ == "__main__":
    unittest.main()
