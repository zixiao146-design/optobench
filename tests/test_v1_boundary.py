"""Public view and independently submitted answers, without an inference server."""

import json
from pathlib import Path
import tempfile
import unittest

from optobench.v1 import bank, model, runner
from optobench.v1.common import dumps, jsonl, lines, offer, read
from optobench.v1.judge import compatible, grade
from optobench.v1.methods import tool


class BoundaryTests(unittest.TestCase):
    def test_public_archives_and_model_view(self):
        repo = Path(__file__).resolve().parents[1]
        for suite in ("demo", "dev"):
            questions, _ = bank.load(suite)
            self.assertEqual(questions, lines(repo / "benchmarks/v1" / (suite + ".jsonl")))
            for q in questions:
                expected = dict(q)
                label = expected.pop("id")
                for track in ("direct", "tools"):
                    packet = offer(q, track)
                    request = model.make_request(
                        dict(adapter="ollama", name="offline-test", thinking=False), packet, []
                    )
                    self.assertNotIn(label, dumps(request))
                    self.assertEqual(len(request["messages"]), 2)
                    user = json.loads(request["messages"][1]["content"])
                    self.assertEqual(user.pop("budget"), 0 if track == "direct" else 4)
                    self.assertEqual(user.pop("allowed_tools"), packet["allowed_tools"])
                    self.assertEqual(user, expected)
                    self.assertFalse(
                        {"points", "design", "support", "seed", "evidence"} & user.keys()
                    )

    def test_finite_resolution_and_abstention(self):
        questions, _ = bank.load("dev")
        checked = set()
        for q in questions:
            if q["task"] != "diagnose":
                continue
            mask, state = compatible(q)
            res, _ = tool(q, {"op": "fit", "values": []})
            self.assertEqual([int(v <= 1) for v in res["max_error_in_bounds"]], mask)
            if state == "insufficient":
                checked.add(q["variant"])
                abstain = grade(q, {"op": "final", "values": [0, 0, 0]}, {})
                self.assertEqual(
                    [abstain[k] for k in ("valid", "success", "abstain", "unsupported")],
                    [1, 0, 1, 0],
                )
        self.assertEqual(checked, {"branch", "mechanism", "phase", "imbalance"})

    def test_duplicate_or_foreign_envelope_and_tampering(self):
        q = runner.select("demo", "direct", task="diagnose", limit=1)[0][0]
        payload = dumps(dict(op="final", values=compatible(q)[0]))
        entry = {"id": q["id"], "answer": payload}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for wrong in ([entry, entry], [dict(entry, id="foreign")]):
                (folder / "submissions.jsonl").write_text(jsonl(wrong))
                with self.assertRaises(ValueError):
                    runner.submission_map(folder, [q])
            filename = folder / "answers"
            filename.write_text(jsonl([entry]))
            dest = folder / "accepted"
            runner.run(
                dest,
                runner.participant("submission"),
                submissions=filename,
                filters={"task": "diagnose", "limit": 1},
            )
            self.assertEqual(runner.score(dest)[0]["success"], 1)
            self.assertEqual(read(dest / "run.json")["n"], 1)
            (dest / "submissions.jsonl").write_text(jsonl([dict(entry, answer="{}")]))
            with self.assertRaisesRegex(ValueError, "submission changed"):
                runner.score(dest)
