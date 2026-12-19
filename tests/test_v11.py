"""Physics, finite evidence, constrained solving and adversarial protocol cases."""

from pathlib import Path
import math
import tempfile
import unittest
from unittest.mock import patch
from optobench.v1.common import dumps, strict, read, lines
from optobench.v11 import adapter, bank, core, engine, judge, runner, solver, metrics
from optobench.v11.ledger import Journal


def reply(text, status="stop"):
    return dict(
        status="received",
        seconds=0.005,
        raw=dumps(
            dict(
                message=dict(content=text),
                done=True,
                done_reason=status,
                prompt_eval_count=100,
                eval_count=20,
            )
        ),
    )


class Physics(unittest.TestCase):
    def test_independent_sign_ports_and_loss(self):
        for p in ([1.0, 1.0, 0.0], [0.8, 0.6, 0.3], [0.0, 1.0, -0.9]):
            for x in (0, math.pi / 2, -1.3, 2 * math.pi):
                total = 0
                for port in (0, 1):
                    field = solver.response("mzi", p, "field", port, [x])
                    power = solver.response("mzi", p, "power", port, [x])[0]
                    total += power
                    self.assertAlmostEqual(sum(z * z for z in field), power)
                    self.assertLess(
                        judge.error(field, judge.truth("mzi", p, "field", port, [x])), 1e-13
                    )
                self.assertAlmostEqual(total, (p[0] ** 2 + p[1] ** 2) / 2)
        self.assertAlmostEqual(
            solver.response("mzi", [1.0, 1.0, 0.0], "field", 1, [math.pi / 2])[1], -0.5
        )
        for p in ([0.88, 0.995], [0.96, 0.98], [0.995, 0.88]):
            for ch in ("power", "field"):
                x = [-0.11, 0, 0.08]
                self.assertLess(
                    judge.error(
                        solver.response("ring", p, ch, 0, x), judge.truth("ring", p, ch, 0, x)
                    ),
                    1e-11,
                )
            self.assertAlmostEqual(
                judge.truth("ring", p, "field", 0, [0.0])[0], (p[1] - p[0]) / (1 - p[0] * p[1])
            )

    def test_pairs_and_configuration(self):
        q, k = bank.load("dev")
        info = bank.audit(q, k)
        self.assertEqual((info["mothers"], info["pairs"]), (160, 32))
        self.assertEqual(set(info["layers"]), {"unique", "equivalent", "insufficient"})
        for r in metrics.controls(q, k):
            self.assertLessEqual(max(r["set_hits"], r["level_hits"]), r["n"] // 2)
        for item in q:
            offer = core.packet(item, "tools")
            key = k[item["id"]]
            rec = engine.session(offer, "dev", dict(kind="B1"))
            self.assertTrue(engine.score(item, key, rec)["success"])
            self.assertEqual(rec["cost"]["legal"], 1)
            if item["task"] == "diagnose":
                mask, state = judge.support(item)
                reverse = {**item, "candidates": item["candidates"][::-1]}
                self.assertEqual(judge.support(reverse), (mask[::-1], state))
                if item["variant"] == "branch" and item["channel"] == "power":
                    c = item["candidates"]
                    self.assertTrue(
                        any(
                            c[i][1] == c[j][1][::-1] and mask[i] == mask[j]
                            for i in range(3)
                            for j in range(i)
                        )
                    )
            if item["variant"] == "match":
                p = rec["final"]
                self.assertTrue(judge.grade(item, key, [p[1], p[0], *p[2:]])["success"])
            if item["task"] == "design":
                other = dict(
                    key, witness=[0.91, 0.91] if item["device"] == "ring" else [0.46, 0.46, 2.0]
                )
                self.assertFalse(judge.grade(item, other, rec["final"])["success"])

    def test_public_solver_has_no_judge(self):
        qs, _ = bank.load("demo")
        for item in qs:
            visible = core.packet(item, "tools")
            with (
                patch.object(judge, "truth", side_effect=AssertionError),
                patch.object(Path, "open", side_effect=AssertionError),
            ):
                rec = engine.session(visible, "test", dict(kind="B1"))
                self.assertIsNone(rec["failure"])
                body = adapter.wire(visible, dict(name="stub", think=False), [])
            self.assertNotIn(item["id"], dumps(body))
            self.assertFalse(
                set(strict(body["messages"][1]["content"]))
                & {"witness", "level", "seed", "hold", "group"}
            )
        a = bank.identity("mzi", [0.7, 0.9, math.pi / 3])
        self.assertEqual(a, bank.identity("mzi", [0.9, 0.7, math.pi / 3 + 2 * math.pi]))


class Protocol(unittest.TestCase):
    cfg = dict(kind="ollama", name="stub", think=None)

    def test_four_charged_errors_and_finality(self):
        q = runner.select("demo", "tools", dict(task="design"))[0][0]
        msgs = [
            "oops",
            dumps(dict(op="bad")),
            dumps(dict(op="check", values=[3] * q["length"])),
            dumps(dict(op="design")),
            dumps(dict(op="design")),
        ]
        r = engine.session(q, "id", dict(kind="client"), exchange=lambda _, h, t: msgs[len(h)])
        self.assertEqual(
            (r["cost"]["actions"], r["cost"]["errors"], r["cost"]["analytic"], r["failure"]),
            (4, 3, 1, "budget"),
        )
        wrong = dumps(dict(op="final", values=[-3] * q["length"]))
        r = engine.session(q, "id", dict(kind="client"), exchange=lambda *_: wrong)
        self.assertEqual(len(r["steps"]), 1)
        self.assertEqual(judge.grade(q, {}, r["final"])["reason"], "bounds")
        r = engine.session(
            q, "id", dict(kind="client"), exchange=lambda _, h, t: msgs[0] if not h else wrong
        )
        self.assertEqual((r["cost"]["actions"], r["cost"]["errors"]), (1, 1))
        m = next(q for q in bank.load("dev")[0] if q["variant"] == "mechanism")
        r = engine.session(
            core.packet(m, "tools"),
            "id",
            dict(kind="client"),
            exchange=lambda *_: dumps(dict(op="test")),
        )
        self.assertEqual((r["cost"]["evaluations"], r["cost"]["actual_evaluations"]), (60, 60))
        self.assertEqual(engine.act(m, dumps(dict(op="test")), r["cost"], 1)[1]["error"], "limit")

        def slow(*_):
            raise core.Expired

        self.assertEqual(
            engine.act(
                m,
                dumps(dict(op="test")),
                dict(evaluations=0, analytic=0, iterations=0),
                1,
                backend=slow,
            )[1]["error"],
            "tool_timeout",
        )

    def test_durable_quota_and_immutable_transcript(self):
        with tempfile.TemporaryDirectory() as td:
            db = Journal(td)
            dest = Path(td) / "fixture"
            tx = []

            def send(req):
                tx.append(req)
                return reply("{}", status="length")

            runner.run(dest, "demo", "tools", "stub", self.cfg, {"limit": 1}, db=db, sender=send)
            self.assertEqual(len(tx), 1)
            self.assertEqual(runner.replay(dest, Journal(td, True))[0]["reason"], "truncated")
            with patch("optobench.v11.ledger.TOTAL", 1), self.assertRaisesRegex(ValueError, "预算"):
                db.exchange("pilot", "new", {}, send)
            self.assertEqual(len(tx), 1)
            db.db.execute("UPDATE replies SET body='{}'")
            db.db.commit()
            with self.assertRaisesRegex(ValueError, "原始回复"):
                runner.replay(dest, Journal(td, True))
            db.close()

    def test_tool_history_and_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            runner.run(path, "demo", "tools", "B1", dict(kind="B1"), {"limit": 1})
            q = lines(path / "questions.jsonl")[0]
            a = path / "sessions" / q["id"] / "turn-0.json"
            original = read(a)
            a.write_text(dumps(dict(original, response={})))
            with self.assertRaisesRegex(ValueError, "action trace"):
                runner.replay(path)
