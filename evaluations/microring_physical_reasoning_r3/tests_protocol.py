"""Synthetic boundary checks. No model or private data access."""

import json
import tempfile
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import numpy as np
from . import ledger, messages as msg, physics, baselines, scoring, contrasts
from .common import compact, save
from .schedule import roster, schedule_summary


class Protocol(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = physics.generate(6381904, 1)
        cls.obs = physics.observe(cls.f)
        cls.pack = baselines.evaluate(cls.obs)

    def request(self, a="Q-C", v=""):
        return msg.request(self.obs, self.pack, a, v)

    def body(self, a):
        return dict(
            seconds=1,
            error=None,
            raw=compact(
                dict(
                    done=True,
                    message=dict(content=a),
                    prompt_eval_count=100,
                    eval_count=35,
                )
            ),
        )

    def test_public(self):
        actual = set(self.obs)
        self.assertEqual(
            actual,
            set(
                "x y phase field reference sigma lsb response resolution field_x field_sigma".split()
            ),
        )
        for a in ("Q-A", "Q-B", "Q-C", "Q-D", "Q-E", "Qold"):
            text = self.request(a)["messages"][1]["content"]
            for key in (
                "visible",
                "support",
                "eligible",
                "group",
                "sufficient",
                "log_odds",
                "evidence",
                "seed",
                "truth",
                "validation",
                "kind",
                "stratum",
            ):
                self.assertNotIn('"' + key + '":', text)
            self.assertNotIn(self.f.metadata["group"], text)
        self.assertEqual(
            len(self.request()["messages"][-1]["content"].encode()),
            len(self.request("Q-E")["messages"][-1]["content"].encode()),
        )
        self.assertNotIn('"bic":', compact(self.request("Q-E")))
        a = self.request("Qold")["messages"][-1]["content"]
        self.assertNotIn("field_sigma", a)
        self.assertNotIn('"field":', a)
        self.assertEqual(self.request(), self.request(v="repeat"))

    def test_invert(self):
        orig = self.pack["arms"]["B6"]
        for v in ("unit", "reverse", "swap", "shift", "wording"):
            r = msg.basic(self.obs, v)
            scale, offset = msg.coordinates(v)
            x = np.asarray(r["x"]) / scale - offset
            idx = np.argsort(x)
            np.testing.assert_allclose(x[idx], self.obs["x"], atol=1e-10)
            np.testing.assert_array_equal(np.asarray(r["y"])[idx], self.obs["y"])
            ans = {
                **orig,
                "center": (orig["center"] + offset) * scale,
                "width": orig["width"] * scale,
            }
            z = msg.parse(self.body(compact(ans)), self.request(v=v), v)["decision"]
            for k in ("width", "center"):
                self.assertAlmostEqual(z[k], orig[k], places=10)
            self.assertEqual(sorted(orig["mechanisms"]), z["mechanisms"])
        a, b = (
            self.request(v=v)["messages"][-1]["content"].splitlines()[-1]
            for v in ("", "swap")
        )
        self.assertEqual(json.loads(a), json.loads(b))
        self.assertNotEqual(a, b)

    def test_first(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            body = self.request()
            save(p / "intent.json", body)
            with patch.object(ledger, "http", side_effect=AssertionError):
                first = ledger.exchange(p, body)
                self.assertIn("uncertain", first["error"])
                self.assertEqual(first, ledger.exchange(p, body))
                with self.assertRaises(ValueError):
                    ledger.exchange(p, self.request("Q-B"), review=True)
                save(p / "first.json", {**first, "raw": "other"})
                with self.assertRaises(ValueError):
                    ledger.exchange(p, body, review=True)

    def test_scoring(self):
        a = self.pack["arms"]["B6"]
        for value in [
            dict(a, p=True),
            dict(a, mechanisms=["split", "split"]),
            dict(a, p=-1),
        ]:
            self.assertIsNone(
                msg.parse(self.body(compact(value)), self.request())["decision"]
            )
        for content in [
            compact(a)[:-1] + ',"p":0.5}',
            json.dumps(dict(a, p=float("nan"))),
        ]:
            self.assertIsNone(msg.parse(self.body(content), self.request())["decision"])
        gold = dict(
            kind="single",
            evidence="ambiguous",
            support=["single", "split"],
            shape=False,
            sufficient=False,
            direction="under",
            adequate="yes",
            width=0.05,
            center=0.0,
            power=[1] * 97,
            complex=None,
        )
        bad = scoring.score(self.obs, self.pack, gold, dict(a, p=0.5, branch="under"))
        self.assertEqual(
            (bad["direction_correct"], bad["direction_loss"], bad["half_unique"]),
            (1, 1, 1),
        )
        ok = scoring.score(
            self.obs,
            self.pack,
            gold,
            dict(a, p=0.5, branch="both", mechanisms=["single", "split"]),
        )
        self.assertEqual((ok["mechanism_ok"], ok["dual"]), (1, 1))
        self.assertEqual(scoring.score(self.obs, self.pack, gold, None)["rmse"], 2.0)

    def test_schedule(self):
        self.assertEqual(schedule_summary(1200)["jobs"], 10120)
        seq = [r[-1] for r in roster(1200) if r[3] == "Q-D"]
        self.assertTrue(all(seq.count(j) == 200 for j in range(6)))
        out = contrasts.tests(
            [0, 1], [1, 1], [0, 0], [1, 1], [1, 1], [1, 1], [0, 0], [0, 0], [1, 1]
        )
        self.assertEqual(out["bridge_interaction"]["delta"], -0.5)
        self.assertEqual(out["tool_rule"]["delta"], -1)
