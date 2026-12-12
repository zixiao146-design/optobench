"""Offline regressions using the historical published opening; no private caches required."""

import unittest

import numpy as np

from .realfeatures import q_diagnostic
from .realstats import DEFAULT, grouping, rows, wang49


class RealAudit(unittest.TestCase):
    def test_published_power_and_loo(self):
        record = next(
            r
            for r in rows(DEFAULT / "metrics.csv")
            if r["id"] == "Wang-049" and r["method"] == "M0"
        )
        measured = wang49(DEFAULT, record)
        self.assertEqual(measured["removed_indices"], [4, 6, 7, 14, 15, 41, 42, 44])

    def test_quantization_and_machine_precision(self):
        discrete = np.tile(np.arange(100) / 64, 10)
        self.assertEqual(q_diagnostic(discrete)[2], 1 / 64)
        discrete[65] = np.nextafter(discrete[65], 2)
        self.assertIsNone(q_diagnostic(discrete)[2])

    def test_distinct_detunings_and_shared_scan_centers(self):
        table = list(rows(DEFAULT / "inventory.csv"))

        def count(source):
            return len({grouping(r) for r in table if r["source"] == source})

        self.assertEqual(count("Chen-Caltech"), 7)
        self.assertEqual(count("Xiang"), 2)
        self.assertEqual(count("Shi"), 588)
        self.assertEqual(
            sum(r["direction"] == "over" and r["kind"] == "systematic" for r in table),
            57,
        )


if __name__ == "__main__":
    unittest.main()
