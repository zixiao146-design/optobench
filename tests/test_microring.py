import json
import math
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from optobench.microring.config import CONFIG, grid
from optobench.microring.data import Case, development, observe, validate_corpus
from optobench.microring.physics import field_values
from optobench.microring.protocol import Session, replay
from optobench.microring.reference import reference_field, verify_physics
from optobench.microring.run import run_cell
from optobench.microring.scoring import evaluate_prediction, score
from optobench.microring.transport import run_participant

ROOT = Path(__file__).resolve().parents[1]
PROBS = {"under": 0.5, "over": 0.5}


def case(condition):
    return Case("private-case", "private-pair", condition, 0.96, 0.98, 580226)


def request(session, action):
    spec = session.actions[action]
    placeholder = [0.0, 0.0] if spec["kind"] == "field" else [0.0, 1.0]
    expected = [placeholder for _ in spec["phi_rad"]]
    return {"type": "measure", "action": action, "probabilities": PROBS,
            "expected": {"under": expected, "over": expected}}


class PhysicsTests(unittest.TestCase):
    def test_independent_physics_regression(self):
        check = verify_physics()
        self.assertEqual(check["points"], 2001)
        self.assertAlmostEqual(check["h0_under"], 0.33783784, places=8)
        self.assertAlmostEqual(check["h0_over"], -0.33783784, places=8)
        self.assertAlmostEqual(check["t0"], 0.11413440, places=8)
        self.assertLess(check["swapped_power_max_error"], 1e-12)

    def test_paired_power_and_resolving_noise(self):
        under = case("A")
        over = replace(under, a=under.t, t=under.a)
        for action in ("initial_power", "fine_power", "repeat_power"):
            self.assertEqual(observe(under, action, "e0"), observe(over, action, "e0"))
        phase_under = observe(under, "phase_field", "e1")["values"][0]
        phase_over = observe(over, "phase_field", "e1")["values"][0]
        self.assertEqual(phase_under[1], phase_over[1])
        self.assertAlmostEqual(phase_under[0] - phase_over[0], 2 * 25 / 74)
        measured_loss = [observe(sample, "loss_power", "e1")["values"][0] for sample in (under, over)]
        ideal_loss = [abs(reference_field(sample.a * 0.98, sample.t, 0)) ** 2 for sample in (under, over)]
        self.assertAlmostEqual(measured_loss[0] - measured_loss[1], ideal_loss[0] - ideal_loss[1])
        validate_corpus(development(), 16)

    def test_holdouts_and_scale(self):
        points = CONFIG["held_out_rad"]
        self.assertTrue(set(points).isdisjoint(grid("initial_grid") + grid("fine_grid") + [0]))
        for a in CONFIG["ranges"]["u"]:
            for t in CONFIG["ranges"]["v"]:
                hwhm = 2 * math.asin((1 - a * t) / (2 * math.sqrt(a * t)))
                self.assertLess(max(map(abs, CONFIG["scored_rad"])), hwhm)
                self.assertGreater(min(abs(p) for p in points if p not in CONFIG["scored_rad"]), hwhm)
        correct = evaluate_prediction(0.96, 0.98, {"field": field_values(0.96, 0.98, points)})
        swapped = evaluate_prediction(0.96, 0.98, {"field": field_values(0.98, 0.96, points)})
        self.assertTrue(correct["pass"])
        self.assertFalse(swapped["pass"])
        self.assertAlmostEqual(swapped["rmse"], swapped["scale"])


class SessionTests(unittest.TestCase):
    def test_cold_start_capability(self):
        for name, expected in {"A": (False, False, False), "B": (False, False, True),
                               "C": (False, True, True), "D": (True, True, True)}.items():
            self.assertEqual(tuple(Session(case(name), n).capable for n in range(3)), expected)
        d = Session(case("D"), 0)
        self.assertTrue(d.has_evidence)
        self.assertEqual(d.spent, 0)

    def test_budget_rejection_and_cache_order(self):
        session = Session(case("B"), 2)
        measure = request(session, "fine_power")
        from optobench.microring import protocol
        seen = []

        def capture(*args):
            seen.append(session.events[-1])
            return observe(*args)

        with patch.object(protocol, "observe", capture):
            first = session.exchange(measure)
            rejected = session.exchange(request(session, "phase_field"))
            cached = session.exchange(measure)
        self.assertEqual(seen, [{"direction": "participant", "message": measure}])
        self.assertEqual(rejected, {"type": "error", "code": "over_budget", "remaining": 1, "cost_total": 1})
        self.assertTrue(cached["cached"])
        self.assertEqual(cached["observation"], first["observation"])
        self.assertEqual(session.spent, 1)
        self.assertTrue(session.capable)
        self.assertFalse(session.has_evidence)
        self.assertEqual(session.exchange({"type": "stop", "probabilities": PROBS})["reason"], "active_stop")
        answer = {"type": "submit", "p_under": 0.5, "verdict": "undetermined",
                  "cost": 1, "evidence_ids": ["e0", "e1"]}
        self.assertEqual(session.exchange({**answer, "evidence_ids": ["e9"]})["code"], "unknown_evidence")
        self.assertEqual(session.exchange(answer)["type"], "submitted")
        grade = score(session)
        self.assertTrue(grade["abstained"] and grade["case_capable"])
        self.assertFalse(grade["joint_success"])
        restored = replay(session.case, 2, session.session_id, session.events)
        self.assertEqual(score(restored), grade)
        self.assertEqual(restored.events, session.events)
        session.events[2]["message"]["cost_total"] = 0
        with self.assertRaises(ValueError):
            replay(session.case, 2, session.session_id, session.events)

    def test_public_start_and_error_never_include_truth(self):
        session = Session(case("B"), 1)
        result = session.exchange(request(session, "phase_field"))
        self.assertEqual(result["code"], "over_budget")
        session.exchange({"type": "measure", "action": "private-case", "a": 0.96, "seed": 580226})
        transcript = json.dumps(session.events)
        for key in ('"a":', '"t":', '"branch":', "private-pair", "private-case", "580226", "_seed"):
            self.assertNotIn(key, transcript)
        self.assertEqual(len(session.observations), 1)

    def test_expert_and_required_evidence(self):
        for condition, budget, expected in [("A", 2, 0), ("B", 2, 2), ("C", 1, 1), ("D", 0, 0)]:
            rows, receipts = run_cell((case(condition), budget))
            by_method = {item["method"]: item for item in rows}
            expert = by_method["expert"]
            self.assertEqual(expert["cost"], expected)
            self.assertEqual(expert["joint_success"], condition != "A")
            self.assertEqual(expert["termination"], "budget_exhausted" if expected else "active_stop")
            self.assertEqual(expert["neutral_without_evidence"], condition == "A")
            self.assertEqual(len(receipts), 5)

    def test_independent_participant_and_score_command(self):
        session = Session(case("C"), 1)
        run_participant([sys.executable, str(ROOT / "examples/third_party.py")], session)
        self.assertTrue(score(session)["joint_success"])
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / "third-party.jsonl"
            subprocess.run([
                sys.executable, "-m", "optobench", "interact", "--condition", "C", "--budget", "1",
                "--out", str(transcript), "--", sys.executable, str(ROOT / "examples/third_party.py"),
            ], env={"OPTOBENCH_JUDGE_DIR": directory}, check=True, capture_output=True)
            grade = subprocess.check_output([
                sys.executable, "-m", "optobench", "score", "--submission", str(transcript),
            ], env={"OPTOBENCH_JUDGE_DIR": directory})
            self.assertTrue(json.loads(grade)["joint_success"])
            events = transcript.read_text().splitlines()
            altered = json.loads(events[1])
            altered["message"]["probabilities"] = {"under": 0.4, "over": 0.6}
            events[1] = json.dumps(altered)
            transcript.write_text("\n".join(events) + "\n")
            rejected = subprocess.run([
                sys.executable, "-m", "optobench", "score", "--submission", str(transcript),
            ], env={"OPTOBENCH_JUDGE_DIR": directory}, capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn(b"recorded transcript", rejected.stderr)
