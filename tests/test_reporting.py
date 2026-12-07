import unittest

from optobench.microring.report import cell_stats


class ReportingTests(unittest.TestCase):
    def test_bootstrap_keeps_twins_and_denominators(self):
        # First pair has two successes, second pair has one. Each draw keeps both twins.
        def row(success, cost, capable=True):
            return {"case_capable": capable, "resolving_evidence": capable, "joint_success": success,
                    "abstained": not success, "unsupported_unique": False, "brier": 0.1, "cost": cost}

        pairs = {"p": [row(True, 1), row(True, 2)], "q": [row(True, 2), row(False, 0)]}
        estimate, draws = cell_stats(pairs, ["p", "q"], [[0, 0], [1, 1], [0, 1]])
        self.assertEqual(estimate["joint_success"], 0.75)
        self.assertEqual(draws["joint_success"], [1, 0.5, 0.75])
        self.assertEqual(estimate["success_cost"], 5 / 3)
        self.assertEqual(draws["success_cost"], [1.5, 2, 5 / 3])
        self.assertIsNone(estimate["unsupported_incapable"])
