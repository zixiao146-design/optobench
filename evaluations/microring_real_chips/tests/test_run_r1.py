import fcntl
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluations.microring_real_chips.acquire import HERE, atomic
from evaluations.microring_real_chips.checks.intake import prepare
from evaluations.microring_real_chips.checks.intake_demo import example
from evaluations.microring_real_chips.checks.run_r1 import run
from evaluations.microring_real_chips.checks.scoring_r1 import score


class ProspectiveRunTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bound, self.runs = self.root / "bound", self.root / "runs"
        manifest = example(self.root / "fixture")
        prepare(manifest, self.bound)
        self.sha = hashlib.sha256((self.bound / "binding.json").read_bytes()).hexdigest()
        self.ids = sorted(p.stem for p in (self.bound / "inputs").glob("*.json"))
        self.model = json.loads((HERE / "freeze.json").read_bytes())["model"]
        self.requests = []

    def http(self, req, timeout):
        if req.full_url.endswith("/tags"):
            content = {"models": [{"name": self.model["model"], "digest": self.model["digest"],
                                   "details": {"quantization_level": self.model["quantization"]}}]}
        else:
            self.assertTrue(req.full_url.endswith("/chat"))
            body = json.loads(req.data)
            view = json.loads(body["messages"][1]["content"])
            self.requests.append(view["start"]["case_id"])
            self.assertIn(self.requests[-1], self.ids)
            self.assertNotIn("fixture-team", str(body))
            self.assertNotIn("branch_gold", str(body))
            content = {"done_reason": "stop", "prompt_eval_count": 100,
                       "message": {"content": json.dumps({"verdict": "undetermined", "p_under": .5,
                                                          "model": "single_sufficient"})}}
        return io.BytesIO(json.dumps(content).encode())

    def launch(self):
        return run(self.bound, self.runs, self.sha, purpose="synthetic-format-fixture")

    def test_participant_scoring_and_offline_resume(self):
        with patch("urllib.request.urlopen", self.http):
            with self.assertRaisesRegex(ValueError, "prospective"):
                run(self.bound, self.runs, self.sha)
            self.assertEqual(self.launch()["groups"], 3)
        self.assertEqual(self.requests, [uid for uid in self.ids for _ in range(2)])
        group = self.runs / self.ids[0] / "group.json"
        original = json.loads(group.read_bytes())
        self.assertEqual(len(original["wire_sha256"]), 4)
        self.assertEqual(len(original["arms"]), 5)
        # A crash after the two replies but before group.json is recoverable even offline.
        group.unlink()
        unchanged = {p: p.read_bytes() for uid in self.ids for p in (self.runs / uid).glob("Q*.json")}
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected request")):
            self.launch()
            self.launch()
        self.assertEqual(original["arms"], json.loads(group.read_bytes())["arms"])
        self.assertTrue(all(p.read_bytes() == data for p, data in unchanged.items()))
        results = score(self.bound, self.runs, self.root / "scores", expected_binding=self.sha)
        self.assertEqual((results["sessions"], results["legal"]), (3, 15))

    def test_partial_intent_is_recorded_as_unknown_without_retry(self):
        def interrupted(req, timeout):
            if req.full_url.endswith("/chat") and self.requests:
                raise KeyboardInterrupt
            return self.http(req, timeout)
        with patch("urllib.request.urlopen", interrupted), self.assertRaises(KeyboardInterrupt):
            self.launch()
        folder = self.runs / self.ids[0]
        partial = folder / "Qextra.intent.json"
        self.assertTrue(partial.exists())
        original = partial.read_bytes()
        with patch("urllib.request.urlopen", self.http):
            self.launch()
        self.assertEqual(partial.read_bytes(), original)
        self.assertEqual(self.requests.count(self.ids[0]), 1)
        self.assertEqual(self.requests[1:], [uid for uid in self.ids[1:] for _ in range(2)])
        unknown = json.loads((folder / "Qextra.json").read_bytes())
        self.assertIsNone(unknown["raw"])
        self.assertIn("outcome unknown", unknown["error"])
        group = json.loads((folder / "group.json").read_bytes())
        self.assertIsNone(group["arms"]["Qextra"]["answer"])
        self.assertIsNotNone(group["arms"]["Rextra"]["answer"])
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected request")):
            self.launch()
            result = score(self.bound, self.runs, self.root / "scores", expected_binding=self.sha)
        self.assertEqual((result["sessions"], result["legal"]), (3, 14))

    def test_score_checks_observations_and_first_replies_of_registered_fixture(self):
        with patch("urllib.request.urlopen", self.http):
            self.launch()
        uid = self.ids[0]
        observation = self.bound / "inputs" / (uid + ".json")
        changed = json.loads(observation.read_bytes())
        changed["start"]["initial"]["values"][0] += 0.01
        first_reply = self.runs / uid / "Qold.json"
        edits = [(observation, json.dumps(changed).encode(), "observation digest"),
                 (first_reply, first_reply.read_bytes() + b" ", "first wires")]
        for path, replacement, reason in edits:
            with self.subTest(file=path.name):
                out = self.root / ("score-" + path.name)
                original = path.read_bytes()
                path.write_bytes(replacement)
                try:
                    with self.assertRaisesRegex(ValueError, reason):
                        score(self.bound, self.runs, out, expected_binding=self.sha)
                    self.assertFalse(out.exists())
                finally:
                    path.write_bytes(original)
        for marker in ("run.json", "run.lock"):
            (self.runs / marker).unlink()
            with self.assertRaisesRegex(ValueError, "run.json receipt"):
                score(self.bound, self.runs, self.root / "score-no-receipt", expected_binding=self.sha)

    def test_unadmitted_or_changed_inputs_stop_before_model(self):
        path = self.bound / "inputs" / (self.ids[-1] + ".json")
        extra = path.with_name("00000000000000000004.json")
        extra.write_bytes(path.read_bytes())
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected request")):
            with self.assertRaisesRegex(ValueError, "admitted roster"):
                self.launch()
            extra.unlink()
            with self.assertRaisesRegex(ValueError, "pre-run SHA"):
                run(self.bound, self.runs, "0" * 64)
            data = json.loads(path.read_bytes())
            data["start"]["initial"]["values"][0] += .2
            atomic(path, data)
            with self.assertRaisesRegex(ValueError, "observation digest"):
                self.launch()

    def test_concurrent_writer_and_wrong_model(self):
        self.runs.mkdir()
        with (self.runs / "run.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                self.launch()
        self.model["digest"] = "wrong"
        with patch("urllib.request.urlopen", self.http), self.assertRaisesRegex(RuntimeError, "frozen model digest"):
            self.launch()
        self.assertEqual(self.requests, [])


if __name__ == "__main__":
    unittest.main()
