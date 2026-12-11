from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluations.microring_real_chips.acquire import atomic
from evaluations.microring_real_chips.binding import digest
from evaluations.microring_real_chips.checks import public_statistics_r1, scoring_r1
from evaluations.microring_real_chips.checks.intake import SCHEMA


RELEASE = Path(__file__).resolve().parents[1] / "results"


def make_case(root, gold, sufficient, p_under):
    """Write one synthetic trajectory in the bound-map and five-arm run formats."""
    bound, runs = root / "bound", root / "runs"
    uid = "test-case"
    target = {"power": [1], "phase": [None]}
    mapping = [dict(id=uid, src="test-source", lab="test-lab", chip_id="chip", device_id="device",
                    window_role="fixed_power", kind="systematic", selection="all", branch_gold=gold,
                    sufficiency=sufficient, split_gold=None, split_visible=None, independent_negative=False)]
    atomic(bound / "map.json", mapping)
    atomic(bound / "judge" / (uid + ".json"), target)
    atomic(bound / "binding.json", {"inputs": {uid: "input"}, "targets": {uid: digest(target)},
                                   "mapping": digest(mapping)})
    arms = {}
    for arm in ("Qold", "Rold", "Min", "Rextra", "Qextra"):
        p = p_under if arm == "Qold" else 0.1
        answer = None if p is None else dict(verdict="over" if p < .5 else "under", model="single_sufficient",
                                             cost=0, p_under=p, power=[1], phase=[0], field=[[1, 0]])
        arms[arm] = dict(answer=answer, error="no answer" if answer is None else None,
                         seconds=0, packet_sha256="test-packet", fit_failed=False)
    atomic(runs / uid / "group.json", {"input": "input", "arms": arms})
    return bound, runs


def bind_provenance(bound, purpose):
    binding = json.loads((bound / "binding.json").read_text())
    provenance = dict(schema=SCHEMA, purpose=purpose)
    manifest, intake = {**provenance, "cases": []}, {**provenance, "admitted": 1}
    for name, record in (("evidence-manifest.json", manifest), ("intake-report.json", intake)):
        atomic(bound / name, record)
    binding.update(**provenance, evidence=digest(manifest), intake=digest(intake))
    atomic(bound / "binding.json", binding)
    return binding, manifest, intake


class DirectionLossTest(unittest.TestCase):
    def test_prospective_receipt_roster_and_first_wires(self):
        # Replay an archived fixture locally to exercise the run-ledger format.
        with TemporaryDirectory() as temp:
            root = Path(temp)
            bound, runs = root / "bound", root / "runs"
            case = json.loads((RELEASE / "examples/coherent.json").read_text())
            uid = case["id"]
            atomic(bound / "inputs" / (uid + ".json"), case["input"])
            atomic(bound / "map.json", [case["truth"]])
            atomic(bound / "judge" / (uid + ".json"), case["target"])
            atomic(bound / "binding.json", {"inputs": {uid: digest(case["input"])},
                                            "targets": {uid: digest(case["target"])}, "mapping": digest([case["truth"]])})
            bind_provenance(bound, "prospective")
            anchor = hashlib.sha256((bound / "binding.json").read_bytes()).hexdigest()
            out = root / "scores"
            def score_run():
                return scoring_r1.score(bound, runs, out, expected_binding=anchor)
            with self.assertRaisesRegex(ValueError, "run.json receipt"):
                score_run()
            marker = dict(schema=SCHEMA, purpose="prospective", binding_sha256=anchor,
                          model=json.loads((RELEASE.parent / "freeze.json").read_text())["model"])
            for key, value in (("purpose", "synthetic-format-fixture"), ("binding_sha256", "0"*64), ("model", {})):
                atomic(runs / "run.json", {**marker, key: value})
                with self.assertRaisesRegex(ValueError, "intake receipt or frozen model"):
                    score_run()
            atomic(runs / "run.json", marker)
            with self.assertRaisesRegex(ValueError, "admitted roster"):
                score_run()
            folder = runs / uid
            for name, wire in case["wire"].items():
                atomic(folder / name, wire)
            with self.assertRaisesRegex(ValueError, "incomplete first-wire ledger"):
                score_run()
            hashes = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in case["wire"]}
            atomic(folder / "group.json", {**case["group"], "wire_sha256": hashes})
            reply = folder / "Qold.json"
            reply.write_bytes(reply.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "first wires"):
                score_run()
            atomic(reply, case["wire"]["Qold.json"])
            self.assertEqual(score_run()["legal"], 5)

    def test_negative_guard_counts_chips(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            bound, runs = make_case(root, None, None, .1)
            row = json.loads((bound / "map.json").read_text())[0]
            group = json.loads((runs / "test-case/group.json").read_text())
            target = json.loads((bound / "judge/test-case.json").read_text())
            mapping, inputs, targets = [], {}, {}
            for uid, chip, negative, q, r in [
                ("a", "chip-1", True, "mismatch", "mismatch"),
                ("b", "chip-1", True, "invalid", "single_sufficient"),
                ("c", "chip-2", True, "single_sufficient", "invalid"),
                ("d", "chip-3", False, "mismatch", "mismatch"),
            ]:
                mapping.append({**row, "id": uid, "chip_id": chip, "independent_negative": negative})
                inputs[uid], targets[uid] = group["input"], digest(target)
                atomic(bound / "judge" / (uid + ".json"), target)
                session = deepcopy(group)
                for arm, response in (("Qextra", q), ("Rextra", r)):
                    if response == "invalid":
                        session["arms"][arm]["answer"] = None
                        session["arms"][arm]["error"] = "no answer"
                    else:
                        session["arms"][arm]["answer"]["model"] = response
                atomic(runs / uid / "group.json", session)
            atomic(bound / "map.json", mapping)
            atomic(bound / "binding.json", {"inputs": inputs, "targets": targets, "mapping": digest(mapping)})
            out = root / "scores"
            scoring_r1.score(bound, runs, out)
            counted = public_statistics_r1.recount(out, root / "recount")
            self.assertEqual(counted["negative_guard"], {
                "Qextra": {"false_chip_k": 1, "independent_chips_n": 2},
                "Rextra": {"false_chip_k": 2, "independent_chips_n": 2},
            })
            summary = json.loads((out / "summary.json").read_text())
            summary["negative_guard"]["Qextra"]["false_chip_k"] = 2
            atomic(out / "summary.json", summary)
            with self.assertRaisesRegex(ValueError, "negative_guard/Qextra/false_chip_k"):
                public_statistics_r1.recount(out, root / "second-recount")

    def test_pre_run_binding_and_purpose(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            bound, runs = make_case(root, "over", False, .1)
            path = bound / "binding.json"
            purpose = "synthetic-format-fixture"
            binding, manifest, intake = bind_provenance(bound, purpose)
            anchor = hashlib.sha256(path.read_bytes()).hexdigest()
            out = root / "scores"

            with self.assertRaisesRegex(ValueError, "expected-binding"):
                scoring_r1.score(bound, runs, out)
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "pre-run SHA-256"):
                scoring_r1.score(bound, runs, out, expected_binding=anchor)
            atomic(path, binding)
            for name, original in (("evidence-manifest.json", manifest), ("intake-report.json", intake)):
                atomic(bound / name, {**original, "altered": True})
                with self.assertRaisesRegex(ValueError, name):
                    scoring_r1.score(bound, runs, out, expected_binding=anchor)
                atomic(bound / name, original)
            self.assertFalse(out.exists())

            scored = scoring_r1.score(bound, runs, out, expected_binding=anchor)
            recounted = public_statistics_r1.recount(out, root / "recount")
            for report in (scored, recounted, json.loads((root / "recount/public-recount.json").read_text())):
                self.assertEqual(report["purpose"], purpose)
                self.assertEqual(report["binding_sha256"], anchor)

            atomic(path, {**binding, "inputs": {}, "targets": {}})
            empty_anchor = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "zero admitted inputs"):
                scoring_r1.score(bound, runs, root / "empty", expected_binding=empty_anchor)
            self.assertFalse((root / "empty").exists())

    def test_endpoint_membership_and_loss(self):
        cases = [
            # gold, evidence, p(under), E1 loss, direction-only loss; None loss = outside panel.
            ("over", False, .1, 1, 0),
            ("over", False, .9, 1, 1),
            ("over", True, .1, 0, 0),
            ("over", True, .9, 1, 1),
            ("over", None, .1, None, 0),
            ("over", None, .5, None, 1),
            ("under", True, .5, 0, 0),
            ("over", True, .5, 1, 1),
            (None, False, .1, 1, None),
            (None, None, .1, None, None),
            ("over", False, None, 1, 1),
            ("over", True, None, 1, 1),
        ]
        for gold, sufficient, p, e1, conditional in cases:
            with self.subTest(gold=gold, sufficient=sufficient, p=p), TemporaryDirectory() as temp:
                root = Path(temp)
                bound, runs = make_case(root, gold, sufficient, p)
                out = root / "score"
                summary = scoring_r1.score(bound, runs, out)
                self.assertEqual(summary, json.loads((out / "summary.json").read_text()))
                self.assertEqual(summary["scoring_revision"], "real-chips-r1")
                recount = public_statistics_r1.recount(out, root / "recount")
                for panel, expected in (("E1", e1), ("direction_only", conditional)):
                    self.assertEqual(recount[panel], int(expected is not None))
                    selected = summary[panel]["top_half"]["Qold"]
                    if expected is None:
                        self.assertIsNone(selected)
                    else:
                        self.assertEqual(selected["risk"], expected)
                        self.assertEqual(selected["mass"], .5)
                self.assertEqual(recount["direction_half_risks"]["Qold"], conditional)
                self.assertEqual(recount["e1_half_risks"]["Qold"], e1)
                self.assertEqual(recount, json.loads((root / "recount/public-recount.json").read_text()))

    def test_historical_public_outputs(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            recount = public_statistics_r1.recount(RELEASE, out)
            self.assertEqual((recount["direction_only"], recount["E1"]), (57, 0))
            for name in ("direction-at-half.csv", "public-recount.json"):
                self.assertEqual((out / name).read_bytes(), (RELEASE / "diagnostics" / name).read_bytes())

    def test_frozen_outputs_protected(self):
        with self.assertRaises(ValueError):
            scoring_r1.score(RELEASE, RELEASE, RELEASE / "r1")
        with self.assertRaises(ValueError):
            public_statistics_r1.recount(RELEASE, RELEASE / "r1")


if __name__ == "__main__":
    unittest.main()
