"""Offline regression; no generation. Force stage order with explicit protocol test doubles."""

import unittest, sys, copy, json, tempfile
from unittest.mock import patch
from pathlib import Path
import numpy as np
from pic_models.rev1 import A, OLD, verify, client, cascade
from pic_models.rev1.public import *
from pic_models.rev1.experiment import cal, bank, agenda, uid
from pic_models.rev1.engine import generate, MODEL, OPTIONS
from pic_models.r3.io import read, save, digest, sha
from pic_models.r3.records import check_one, same, raw_check
from pic_models.r3.judge import measurements
from pic_models.rev1.legacy import verify_states
from pic_models.rev1.grade import values
from pic_models.rev1.certificate import assess
from pic_models.rev1.retrospective import METHODS


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.states = read(A / "legacy/states.json.gz")
        cls.dev = bank("dev")["groups"]
        cls.dir = A / "dev"

    def test_nine(self):
        counter = read(A / "audit/diagnosis_counterexamples.json")
        self.assertEqual(len(counter), 9)
        for v in counter:
            r = read(OLD / "formal/shards" / (v["key"] + ".gz"))
            a = assess(r["public"], r["paid"], values(r["calls"]))
            self.assertTrue(a["resolved"])
            self.assertIn("extra-", a["confirmed"])
            self.assertNotIn("extra-", v["original_support"])

    def test_legacy_timing(self):
        rows = [
            q
            for q in read(A / "audit/llm_design_information.json")
            if q["accepted"] and q["reach"] == "INFEASIBLE"
        ]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertFalse(row["received_design_check"])
            r = read(OLD / "formal/shards" / (row["key"] + ".gz"))
            p = r["public"]
            h = self.states[r["run"]["group"]]["latent"]
            packets = []

            def fake(op, arg):
                if op == "prior":
                    return True
                if op == "buy":
                    return measurements(p, h, arg)
                v = json.loads(arg["prompt"])
                packets.append(v)
                k = v["step"]
                if k == "final":
                    self.assertFalse(v["feasible"])
                    self.assertTrue(len(v["checks"]) == 2)
                    self.assertTrue(
                        all(
                            x["margin"]["floor"] < 0 or x["margin"]["stopped"] < 0
                            for x in v["checks"]
                        )
                    )
                return json.dumps(
                    {k: dict(plan="stop", choose="plain+|plain-", final="accept")[k]}
                )

            res = client.solve(
                dict(public=p, actor="local", level="main", task="design"), fake
            )
            self.assertIsNone(res["error"])
            self.assertEqual([q["step"] for q in packets], ["plan", "choose", "final"])
            self.assertEqual(res["sub"]["intent"], "accept")
            self.assertEqual(res["sub"]["protected"], "uncertain")

    def test_edges(self):
        self.assertEqual(threshold(0), (0.0, 0.0))
        for t in ("missing", "uncertain", "domain", "plain+|extra-"):
            self.assertEqual(parse("choose", json.dumps(dict(choose=t))), t)
        with self.assertRaises(ValueError):
            parse("choose", '{"choose":"plain+|plain+"}')
        q = read(A / "controls/special.json")
        self.assertEqual(q["inadequate"]["outer"], [])
        self.assertEqual(len(q["empty"]["confirmed"]), 4)
        self.assertFalse(q["exhausted"]["resolved"])
        self.assertEqual(q["border"]["state"], "JUDGE_UNRESOLVED")
        test = read(A / "controls/controls.gz")
        for k in ("mzi", "ring"):
            self.assertTrue(
                any(
                    r["p"]["kind"] == k and len(r["a"]["outer"]) == 1
                    for r in test.values()
                )
            )
            self.assertTrue(
                any(
                    r["p"]["kind"] == k and len(r["a"]["confirmed"]) >= 2
                    for r in test.values()
                )
            )

    def test_full_box_controls_and_trivial_strategies(self):
        import csv

        groups = read(A / "controls/controls.gz")
        with (A / "controls/sessions.csv").open() as f:
            items = list(csv.DictReader(f))
        self.assertEqual({i["group"] for i in items}, set(groups))
        self.assertEqual(len(groups), 64)
        for row in items:
            q = groups[row["group"]]
            proof = q["a"]
            verify.proof(q["p"], q["ids"], q["y"], proof)
            self.assertTrue(proof["resolved"])
            if row["domain"] == "S1" and int(row["n"]) > 8:
                self.assertNotEqual(sorted(LABELS), proof["confirmed"])
            if row["domain"] == "S2":
                self.assertNotEqual([row["truth"]], proof["confirmed"])
            if row["domain"] != "S3":
                self.assertIn(row["truth"], proof["outer"])

    def test_intent(self):
        v = dict(domain_ok=True, support=["plain+"], chosen="plain+", feasible=True)
        self.assertEqual(protect(v, "accept"), "accept")
        self.assertEqual(protect(v, "uncertain"), "uncertain")
        self.assertEqual(protect(dict(v, domain_ok=False), "accept"), "domain")
        self.assertEqual(protect(dict(v, feasible=False), "accept"), "uncertain")

    def test_legacy_state(self):
        for key in ("z", "noise"):
            data = copy.deepcopy(self.states)
            v = next(iter(data.values()))
            v["latent"][key][0] += 0.01
            with self.assertRaisesRegex(ValueError, "DEVICE"):
                verify_states(OLD, data)
        same([1.0], [1 + 2.22e-16])
        with self.assertRaises(ValueError):
            same([1.0], [1.000001])
        row = next(iter(self.states.values()))
        r = read(OLD / "formal/shards" / (next(iter(row["keys"])) + ".gz"))
        alt = list(self.states.values())[1]
        with self.assertRaises(ValueError):
            check_one(r, None, OLD / "formal", state=(row["public"], alt["latent"]))

    def test_device_rounding_without_identity_bypass(self):
        """只扰动平台重演路径，归档字节与分片保持不变。"""
        from pic_models.rev1 import legacy
        from pic_models.r3.protocol import groups

        original = legacy.synth
        row = next(groups("formal"))
        key = row["group"]

        def trial(large):
            def perturb(current, calibration):
                p, h = original(current, calibration)
                if current["group"] == key:
                    z = h["z"]
                    z[0] = (
                        z[0] + 0.001
                        if large
                        else np.nextafter(self.states[key]["latent"]["z"][0], np.inf)
                    )
                    self.assertNotEqual(digest(h), self.states[key]["hidden_hash"])
                return p, h

            return perturb

        with patch.object(legacy, "synth", side_effect=trial(False)):
            result = legacy.verify_states(OLD, self.states)
            self.assertEqual(result["numerically_same"], 256)
            self.assertLess(result["identical"], 256)
        with patch.object(legacy, "synth", side_effect=trial(True)):
            with self.assertRaisesRegex(ValueError, "SEED_REPLAY"):
                legacy.verify_states(OLD, self.states)

    def test_no_second_call(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch("urllib.request.urlopen", side_effect=AssertionError("NETWORK")),
        ):
            d = Path(d)
            save(
                d / "requests/test.request.json.gz",
                dict(model=MODEL, options=OPTIONS, keep_alive="5m", stream=False),
            )
            with self.assertRaisesRegex(ValueError, "NO_RESEND"):
                generate(d, "formal", "test", {})

    def test_old_records(self):
        rows = [
            json.loads(x)
            for x in (OLD / "formal/manifest.jsonl").read_text().splitlines()
        ]
        for key in ["first", "unit", "cost", "array", "summary", "port"]:
            ro = next(
                r
                for r in rows
                if r["task"] == "predict"
                and r["domain"] == "S1"
                and r["actor"] == "local"
            )
            r = read(OLD / "formal/shards" / (ro["key"] + ".gz"))
            st = self.states[ro["group"]]
            if key == "first":
                next(t for t in r["calls"] if t[0] == "model")[2] = "{}"
            if key == "cost":
                r["client"]["cost"][2] += 1
            if key == "array":
                r["client"]["sub"]["power"] = []
            if key == "summary":
                r["score"]["rmse"] = 5.0
            if key == "unit":
                r["public"]["length_um"] *= 1e-6
            if key == "port":
                r["public"]["port"] = "OTHER"
            with (
                self.subTest(key),
                self.assertRaisesRegex(
                    ValueError,
                    "FIRST" if key == "first" else "PUBLIC|LEDGER|FORECAST|GRADE",
                ),
            ):
                check_one(r, None, OLD / "formal", state=(st["public"], st["latent"]))

    def test_mutate_revision(self):
        for key in (
            "model",
            "decision",
            "margin",
            "budget",
            "exclusion",
            "proof",
            "obs",
            "missing",
            "noise",
        ):
            t = "diagnose" if key in ("proof", "obs", "exclusion") else "design"
            row = next(
                x
                for x in agenda("dev")
                if x["actor"] == "local" and x["task"] == t and x["domain"] == "S1"
            )
            r = read(self.dir / "shards" / (uid(row) + ".gz"))
            st = copy.deepcopy(self.dev[row["group"]])
            b = r["client"]
            s = b["sub"]
            if key == "noise":
                st["latent"]["noise"][0] += 0.1
            if key == "model":
                r["calls"][-1][2] = "{}"
            if key == "obs":
                r["calls"][1][2][0] = 42.0
            if key == "decision":
                s["intent"] = "FORGED"
            if key == "margin":
                b["views"][-1]["packet"]["checks"][0]["margin"]["trim"] = -1.0
            if key == "missing":
                s.pop("checks")
            if key == "budget":
                b["cost"][1] += 1
            if key == "exclusion":
                r["score"]["reference"]["confirmed"] = []
            if key == "proof":
                r["score"]["reference"]["refs"]["plain+"]["U"] = -1.0
            with self.subTest(key), self.assertRaises(ValueError):
                check_one(
                    r,
                    None,
                    self.dir,
                    state=(st["public"], st["latent"]),
                    revision=verify,
                )

    def test_raw_axis(self):
        r = next(
            v for v in read(OLD / "catalog/roles.json") if v["id"] == "IME_die6_424"
        )
        d = read(OLD / "arrays/preflight/IME_die6_424.json.gz")
        d["x"][0] *= 1e-9
        with self.assertRaisesRegex(ValueError, "AXIS"):
            raw_check(r, OLD / "data", d)

    def test_cascade(self):
        root = A / "cascade/history/0"
        for mode in ("swap", "u", "card", "summary", "power"):
            q = read(root / "spec.json")
            c = read(root / "candidate.json.gz")
            if mode == "swap":
                q["spec"]["output"] = "out1"
            if mode == "u":
                c["trace"][0]["u"] = 4.0
            if mode == "card":
                q["cards"][0]["ng"] += 0.5
            if mode == "summary":
                c["selected"] = (c["selected"] + 1) % 33
            if mode == "power":
                c["trace"][0]["real"][0] += 1.0
            with self.subTest(mode), self.assertRaises(ValueError):
                cascade.verify(q, c)
        for i in ["double4", "hybrid6", "double7"]:
            q = read(A / "specs/new" / (i + ".json"))
            self.assertEqual(cascade.optimize(q)["forward"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for f in ["spec.json", "candidate.json.gz", "verification.json"]:
                save(root / f, read(A / "cascade/history/0" / f))
            save(
                root / "verification.json",
                dict(read(root / "verification.json"), verdict="FAIL"),
            )
            with self.assertRaises(ValueError):
                cascade.replay(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
