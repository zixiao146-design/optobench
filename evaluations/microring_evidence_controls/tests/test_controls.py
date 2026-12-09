"""Regression checks for table identity, missing evidence, penalties and observed-support labels."""
import copy
import unittest
from types import SimpleNamespace
from evaluations.microring_qwen.messages import payload, ORIGINAL
from ..common import json_digest
from ..allocation import PILOT, record
from ..trial import prepare, decode, quality
from ..packet import packet, pool, predictive_check
from ..rules import DEFAULT, features, decide
from ..judge import visible_distance


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.fit, cls.session, cls.cv, _, cls.labels, _ = prepare(
            PILOT, record(PILOT, ("S4", "low", "spectrum"), 12, 3, "smoke"))

    def render(self, kind, order=ORIGINAL):
        s = self.session
        return packet(s.start, s.history, self.fit, kind, order, self.cv)

    def test_real_packet_and_order(self):
        original = payload(self.session.start, self.session.history, self.fit, "C", ORIGINAL)
        self.assertEqual(self.render("old"), original)
        for kind, arm in (("old","Min"),("old","Rold"),("single","Rsingle"),("extra","Rextra"),("echo","Recho")):
            results = []
            for order in (ORIGINAL, tuple(reversed(ORIGINAL))):
                view = decode(self.render(kind, order))
                self.assertEqual(tuple(view["templates"]), order)
                self.assertEqual(set(view["paid"]), set(self.session.history))
                self.assertTrue(all(row[2] in {"opening", *view["paid"]} for row in view["supplement"]["rows"]))
                results.append(decide(features(view, 1., .5), arm, DEFAULT))
            self.assertEqual(*results)
        for kind in ("extra","echo"):
            self.assertEqual(self.render(kind)["messages"][0], self.render("extra")["messages"][0])
        self.assertEqual(len(self.render("extra")["messages"][1]["content"].encode()),
                         len(self.render("echo")["messages"][1]["content"].encode()))
        self.assertEqual({r[1] for r in decode(self.render("single"))["supplement"]["rows"]}, {"single"})

    def test_missing_power_phase_and_direction(self):
        view = decode(self.render("extra"))
        for row in view["supplement"]["rows"]:
            row[3] = 0
            row[7] = None
        view["appendix"]["rows"] = []
        self.assertFalse(pool(view["supplement"]))
        f = features(view, 1., .5)
        self.assertEqual(decide(f, "Rextra", DEFAULT), {"p_under":.5,"verdict":"undetermined","model":"undetermined"})
        self.assertEqual(decide(f, "Min", DEFAULT)["verdict"], "undetermined")
        view = decode(self.render("old"))
        inst = view["start"]["instrument"]
        inst.update(aperture="locked_scalar", reference_link="independent")
        self.assertEqual(features(view, 1., .5)["delta"], 0.)
        inst.update(aperture="local_spectrum", phase_coherent=False)
        self.assertEqual(features(view, 1., .5)["delta"], 0.)

    def test_complexity_and_insufficient_coordinates(self):
        view = decode(self.render("old"))
        for row in view["supplement"]["rows"]:
            row[7] = "1.0000" if row[3] else None
        self.assertLess(features(view, 1., .5)["gain"], 0)
        opening = copy.deepcopy(self.session.start)
        opening["initial"].update(x=[-.02,0,.02],values=[None,0.,.1])
        self.assertEqual(predictive_check(opening, {}), {})
        # Equal raw residuals use a stable physical tie-break; calibrated evidence retains both branches.
        f = features(view, 1., .5)
        self.assertEqual(decide(f, "Min", DEFAULT)["verdict"], "under")
        self.assertEqual(decide(f, "Rold", DEFAULT)["verdict"], "undetermined")

    def test_projected_distance_and_null(self):
        self.assertTrue(self.case.truth["split_injected"])
        self.assertAlmostEqual(visible_distance(self.case, self.session, True), self.labels["visible_model_distance"], places=5)
        null = SimpleNamespace(truth={**self.case.truth, "split":0.})
        self.assertLess(visible_distance(null, self.session), 1e-5)
        self.assertLess(visible_distance(null, self.session, True), 1e-5)

    def test_parser_keeps_truncation_and_errors(self):
        import json
        with self.assertRaisesRegex(ValueError, "length"):
            quality({"error":None, "raw":json.dumps({"done_reason":"length"})})
        with self.assertRaisesRegex(ValueError, "timeout"):
            quality({"error":"timeout", "raw":None})


def smoke():
    result = unittest.TestResult()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
    suite.run(result)
    if not result.wasSuccessful():
        raise AssertionError(result.failures + result.errors)
    return {"checks":result.testsRun, "old_packet_sha256":json_digest(Controls("test_real_packet_and_order").render("old")),
            "fitted_coordinates":next(iter(Controls.cv.values()))[1],
            "projection":Controls.labels["visible_model_distance"]}


if __name__ == "__main__":
    unittest.main()
