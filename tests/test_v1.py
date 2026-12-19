"""Physics, evidence, blinded tool boundary and actual fault injection on development tasks."""

import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from optobench.v1 import bank, model, runner
from optobench.v1.common import read, lines, dumps, offer, write
from optobench.v1.judge import compatible, grade, reference
from optobench.v1.methods import baseline, tool
from optobench.v1.physics import forward, field
from optobench.v1.protocol import decode


class Physics(unittest.TestCase):
    def test_energy_and_reference(self):
        for u, v in ((1, 1), (0.8, 0.52), (0, 1)):
            for x in (0.0, 0.56, -1.2, math.pi, 2 * math.pi):
                p = [u, v, 0.13]
                a, b = field("mzi", p, x)
                self.assertAlmostEqual(abs(a) ** 2 + abs(b) ** 2, (u * u + v * v) / 2)
                self.assertAlmostEqual(a + b, u)
                self.assertAlmostEqual(a, field("mzi", p, x + 2 * math.pi)[0])
        self.assertEqual(field("mzi", [1, 1, 0], 0), (1, 0))
        self.assertAlmostEqual(abs(field("mzi", [1, 1, 0], math.pi)[1]), 1.0)
        self.assertAlmostEqual(field("mzi", [1, 1, 0], math.pi / 2)[1].imag, -0.5)
        for mode, p in (
            ("single", [0.96, 0.98]),
            ("split", [0.96, 0.98, 0.03]),
            ("neighbor", [0.96, 0.98, 0.93, 0.99, 0.1]),
        ):
            for x in (-0.37, -0.01, 0, 0.03, 0.29):
                self.assertAlmostEqual(
                    forward("ring", p, "power", [x], mode)[0],
                    reference("ring", p, "power", [x], mode)[0],
                    places=11,
                )
        self.assertAlmostEqual(field("ring", [0.96, 0.98], 0)[0].real, 0.33783784, places=7)

    def test_independent_dev(self):
        qs, keys, groups = bank.generate("dev", bank.PUBLIC_SEEDS["dev"])
        self.assertFalse(groups & bank.generate("demo", bank.PUBLIC_SEEDS["demo"])[2])
        self.assertEqual(len(qs), 192)
        self.assertEqual(len(set(q["id"] for q in qs)), len(qs))
        levels = set()
        variants = set()
        for q in qs:
            variants.add((q["device"], q["variant"]))
            a, n = baseline(q, "numerical")
            key = keys[q["id"]]
            self.assertEqual(grade(q, a, key)["success"], 1)
            self.assertFalse(
                set(q) & {"points", "design", "seed", "truth", "support", "id_map", "evidence"}
            )
            if q["task"] == "diagnose":
                y, level = compatible(q)
                levels.add((q["device"], level))
                pos = y.index(1)
                chosen = [int(i == pos) for i in range(3)]
                trial = grade(q, {"op": "final", "values": chosen}, key)
                self.assertEqual(trial["unsupported"], int(sum(y) > 1))
                self.assertEqual(trial["success"], int(sum(y) == 1))
                rev = {**q, "candidates": list(reversed(q["candidates"]))}
                self.assertEqual(compatible(rev)[0], y[::-1])
            if q["task"] == "design":
                self.assertFalse(set(q["x"]) & set(key["points"]))
                self.assertEqual(
                    grade(q, dict(op="final", values=[0.0] * q["length"]), key)["reason"], "constraint"
                )
                if q["channel"] == "power":
                    rev = a["values"][:]
                    rev[0], rev[1] = rev[1], rev[0]
                    self.assertNotEqual(a["values"], rev)
                    self.assertEqual(grade(q, dict(op="final", values=rev), key)["success"], 1)
                wrong = {**key, "design": [0.91, 0.91] if q["device"] == "ring" else [0.5, 0.5, 2.5]}
                fail = grade(q, a, wrong)
                self.assertEqual(fail["reason"], "validation")
        self.assertEqual(len(variants), 12)
        self.assertEqual(len(levels), 6)

    def test_invalid(self):
        q = bank.load("dev")[0][0]
        for values in ([True] * q["length"], [float("nan")] * q["length"], [], ["1"] * q["length"]):
            self.assertFalse(grade(q, dict(op="final", values=values), {})["valid"])
        for text in ('{"op":"final","op":"final","values":[]}', '{"op":"final","values":[NaN]}', "{}"):
            with self.assertRaises(ValueError):
                decode(text)


def simulated(msg, finish="stop"):
    return dict(
        status="received",
        seconds=0.001,
        raw=dumps(
            dict(
                choices=[dict(message=dict(content=dumps(msg)), finish_reason=finish)],
                usage=dict(prompt_tokens=100, completion_tokens=11),
            )
        ),
    )


class Ledger(unittest.TestCase):
    cfg = dict(adapter="openai", name="local-simulated-test")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def test_after_send_unknown_and_recovery(self):
        sent = []

        def network(req):
            sent.append(req)
            if len(sent) == 2:
                raise InterruptedError("injected after send")
            return simulated({"op": "final", "values": [1, 0, 0]})

        def invoke():
            runner.run(
                self.out, self.cfg, "dev", filters={"task": "diagnose", "limit": 3}, send=network
            )

        with self.assertRaises(InterruptedError):
            invoke()
        first = next(self.out.rglob("complete.json"))
        snapshot = first.read_bytes()
        invoke()
        invoke()
        self.assertEqual(first.read_bytes(), snapshot)
        self.assertEqual(len(sent), 3)
        with patch.object(model, "post", side_effect=AssertionError):
            rows = runner.score(self.out)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1]["reason"], "send_unknown")
        self.assertEqual(sum(r["calls"] for r in rows), 3)
        self.assertEqual(sum(r["valid"] for r in rows), 2)
        p = next(self.out.rglob("response.json"))
        old = read(p)
        write(p, {**old, "checksum": "broken"})
        with self.assertRaises(ValueError):
            runner.score(self.out)
        write(p, old)
        (self.out / "questions.jsonl").write_text("")
        with self.assertRaises(ValueError):
            runner.score(self.out)

    def test_cap_and_no_leak(self):
        spy = []

        def network(req):
            spy.append(req)
            return simulated({"op": "fit", "values": []})

        runner.run(
            self.out, self.cfg, "dev", "tools", filters={"task": "design", "limit": 1}, send=network
        )
        row = runner.score(self.out)[0]
        self.assertEqual((len(spy), row["tools"], row["calls"], row["reason"]), (5, 4, 5, "budget"))
        q = lines(self.out / "questions.jsonl")[0]
        for req in spy:
            self.assertNotIn(q["id"], dumps(req))
            self.assertNotIn("validation.json", dumps(req))
            self.assertNotIn("points", dumps(json.loads(req["messages"][1]["content"])))
        with self.assertRaises(ValueError):
            tool(q, {"op": "check", "values": [1] * 2000})
        with self.assertRaises(ValueError):
            tool(q, {"op": "fit", "values": [0.1]})

    def test_openai_compatible_and_truncation(self):
        q = offer(bank.load("dev")[0][0], "direct")
        payload = model.make_request(self.cfg, q, [])
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        msg = {"op": "final", "values": [1, 0, 0]}
        self.assertEqual(model.answer(self.cfg, simulated(msg, "length"))[-1], "truncated")
        with (
            patch.dict("os.environ", {"OPTOBENCH_OPENAI_BASE": "http://127.0.0.1:9999/v1"}),
            patch.object(model, "transport", return_value=simulated(msg)["raw"]) as transport,
        ):
            self.assertEqual(decode(model.answer(self.cfg, model.post(self.cfg, payload))[0]), msg)
            self.assertEqual(transport.call_args.args[0], "http://127.0.0.1:9999/v1/chat/completions")

    def test_shards_and_missing(self):
        qs, _ = runner.select("demo", "direct")
        split = [runner.select("demo", "direct", shard=f"{j}/3")[0] for j in range(3)]
        self.assertEqual(sorted(q["id"] for t in split for q in t), sorted(q["id"] for q in qs))
        sub = self.out / "external.jsonl"
        sub.write_text(dumps({"id": qs[0]["id"], "answer": "no JSON"}) + "\n")
        runner.run(self.out, runner.participant("submission"), submissions=sub)
        rows = runner.score(self.out)
        self.assertEqual(len(rows), len(qs))
        self.assertEqual(rows[0]["reason"], "format")
        self.assertEqual(sum(r["reason"] == "missing" for r in rows), 11)
