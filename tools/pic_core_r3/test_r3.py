"""Run from the extracted root with the installed wheel or PYTHONPATH."""

import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from pic_models.r3.protocol import *
from pic_models.r3.io import read, save, digest
from pic_models.r3.judge import synth, measurements, witness, score
from pic_models.r3.engine import generate
from pic_models.r3.records import check_one, match
from pic_models.r3.run import plan

A = Path("artifacts/pic_core_r3")
CAL = read(A / "real/preflight/calibration.json")


class Contracts(unittest.TestCase):
    def test_fixed_denominators(self):
        self.assertEqual(plan(A), read(A / "freeze.json"))
        rows = list(schedule("formal", 4))
        self.assertEqual(len(set(map(uid, rows))), 3984)
        self.assertEqual(
            sum(r["actor"] == "local" and not r["repeat"] for r in rows), 96
        )
        self.assertEqual(
            sum(r["actor"] == "local" and r["repeat"] == 1 for r in rows), 24
        )
        self.assertEqual(
            sum(r["actor"] != "local" and r["level"] == "main" for r in rows), 3072
        )

    def test_original_input_gate(self):
        from pic_models.source import authorize

        for key in ("unknown", "missing", "", None, "verified"):
            for claim in ("complex_field", "deembedded_power", "chip_test"):
                with self.assertRaises(ValueError):
                    authorize(
                        dict(phase=key, reference=key, chip=key, role="HOLDOUT"), claim
                    )

    def test_acquisition(self):
        p, h = synth(next(groups("dev")), CAL)
        self.assertEqual(price(INIT + [-1]), 10)
        self.assertFalse(legal([INIT[0]], INIT, p))
        self.assertFalse(legal([-1], [], dict(p, coherent=False)))
        self.assertFalse(legal([True], [], p))
        self.assertEqual(measurements(p, h, INIT), measurements(p, h, INIT + [-1])[:8])
        self.assertEqual(measurements(p, h, INIT), measurements(p, h, INIT[::-1])[::-1])
        self.assertFalse(
            score(p, h, dict(task="predict", level="low"), {}, [], [17, 0, 0, 0])[
                "budget"
            ]
        )

    def test_reachability(self):
        from collections import Counter

        s = Counter(witness(*synth(q, CAL))[0] for q in groups("dev"))
        self.assertEqual(s, {"SOLVABLE": 84, "INFEASIBLE": 6, "OUT": 6})

    def test_shared_calls(self):
        a, b, c = list(schedule("formal"))[0:3]
        self.assertEqual(len({digest(synth(r, CAL)) for r in (a, b, c)}), 1)

    def test_no_resend_on_uncertain_delivery(self):
        with (
            tempfile.TemporaryDirectory() as root,
            patch("urllib.request.urlopen", side_effect=AssertionError("NETWORK")),
        ):
            from pic_models.r3.engine import OPTIONS, MODEL

            d = Path(root)
            save(
                d / "requests/one.request.json.gz",
                dict(model=MODEL, stream=False, options=OPTIONS, keep_alive="5m"),
            )
            with self.assertRaisesRegex(ValueError, "NO_RESEND"):
                generate(d, "formal", "one", {})

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root) / "f.gz"
            save(dest, [1], True)
            with self.assertRaises(FileExistsError):
                save(dest, [2], True)
            self.assertEqual(read(dest), [1])

    def test_parse_binding(self):
        q = next(r for r in schedule("formal", 4) if r["actor"] == "local")
        p = A / "formal"
        r = read(p / "shards" / (uid(q) + ".gz"))
        c = next(v for v in r["calls"] if v[0] == "model")
        c[2] = "{}"
        with self.assertRaisesRegex(ValueError, "FIRST"):
            check_one(r, CAL, p)

    def test_dropped_denominator(self):
        with self.assertRaises(ValueError):
            match(dict(count=3983), dict(count=3984))

    def test_cross_platform_roundoff(self):
        match([np.nextafter(0.1, 0.0)], [0.1])
        with self.assertRaises(ValueError):
            match([0.10001], [0.1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
