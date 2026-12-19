"""Focused offline tests, including intentional corruption with valid JSON."""

import csv
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit as a  # noqa: E402
import probes  # noqa: E402

DATA = a.ROOT / "artifacts/pic_core_r2/fresh/data"


class Regression(unittest.TestCase):
    def test_install_prefix(self):
        from recheck import installed_in

        with TemporaryDirectory() as td:
            d = Path(td)
            env = d / "venv"
            env.mkdir()
            alias = d / "alias"
            alias.symlink_to(env, target_is_directory=True)
            for name in ("pic_models", "pic_core"):
                (env / name).mkdir()
            paths = {
                name: (env / name).resolve() for name in ("pic_core", "pic_models")
            }
            self.assertTrue(installed_in(alias, paths))
            other = d / "outside" / "pic_models"
            other.mkdir(parents=True)
            (env / "untrusted").symlink_to(other.parent, target_is_directory=True)
            self.assertFalse(
                installed_in(
                    alias, {**paths, "pic_models": env / "untrusted" / "pic_models"}
                )
            )

    def test_export(self):
        table = DATA.parents[1] / "devices.csv"
        scores = a.read(DATA / "measured/score.json")
        pred = a.read(DATA / "measured/predictions.json")
        with table.open() as f:
            rows = list(csv.DictReader(f))
        changes = []
        for rec, row in zip(rows, scores["rows"], strict=True):
            key = rec["device"]
            self.assertEqual(key, row["id"])
            self.assertEqual(int(rec["dips"]), len(row["dips_nm"]))
            target = float(rec["measured_GHz"])
            self.assertEqual(target, row["target_GHz"])
            self.assertAlmostEqual(
                float(rec["delta_um"]), pred["geometry"][key]["delta_m"] * 1e6
            )
            ape = {}
            for method in ("A0", "B0"):
                forecast = float(rec[method + "_GHz"])
                self.assertEqual(forecast, pred["predictions"][key][method])
                err = forecast - target
                self.assertEqual(err, float(rec[method + "_error_GHz"]))
                ape[method] = 100 * abs(err / target)
                self.assertAlmostEqual(
                    ape[method], float(rec[method + "_APE_pct"]), places=12
                )
            changes.append(float(rec["difference_pp"]))
            self.assertAlmostEqual(changes[-1], ape["B0"] - ape["A0"], places=12)
        self.assertAlmostEqual(
            np.mean(changes), scores["metrics"]["B0_minus_A0_pp"], places=12
        )

    def test_records(self):
        a.sources(DATA / "instruments")
        a.external(DATA / "external")
        a.ring(a.read(DATA / "synthetic/ring.json"))
        a.study(DATA / "measured")
        self.assertEqual(len(probes.semantic(DATA)["rejected"]), 17)

    def test_early_rejection(self):
        from pic_models import leaf

        with patch.object(
            leaf, "network", side_effect=AssertionError("backend requested")
        ):
            self.assertEqual(len(probes.inputs()["rejected"]), 13)

    def test_db_per_cm(self):
        # Incorrectly using a power attenuation factor on the field doubles the loss.
        r = a.read(DATA / "external/mzi.json")
        coeff = np.loadtxt(a.DATA / "pdk/pdk.txt")
        z = np.stack([a.direct(w, coeff, 83e-6, 192.3e-6, 4.0) for w in r["grid_m"]])
        r["matrix"] = dict(
            real=z.real.tolist(), imag=z.imag.tolist(), power=(abs(z) ** 2).tolist()
        )
        with self.assertRaisesRegex(ValueError, "pointwise"):
            a.matrix(r, "mzi")

    def test_phase_slope_and_delay(self):
        r = a.read(DATA / "external/mzi.json")
        lam, n, _, ng, _, nd, _ = r["coefficients"]

        def phase(f):
            df = f - a.C / lam
            return (
                -2
                * np.pi
                * (n / lam + ng * df / a.C - nd * lam * lam / (2 * a.C) * df**2)
                * 83e-6
            )

        f = a.C / lam
        tau = -(phase(f + 1e9) - phase(f - 1e9)) / (4 * np.pi * 1e9)
        self.assertAlmostEqual(tau * a.C / 83e-6, ng, places=9)
        self.assertGreater(tau, 0)

    def test_perturbed_input_cannot_keep_identity(self):
        from pic_models import leaf

        with self.assertRaisesRegex(ValueError, "MODEL_SOURCE"):
            leaf.run(leaf.BASE, DATA / "external/perturbed.txt")

    def test_pre_score_isolation(self):
        from pic_models import study
        from pic_models.source import PR

        # Verify which responses would be exposed, without refitting any devices.
        allowed = {PR["reference"]} | {
            "MZIa" + str(n)
            for k in ("calibration", "development")
            for n in PR["groups"][k]
        }
        used = []

        def trace(key):
            self.assertIn(key, allowed)
            used.append(key)

        def reject(key, ref, out):
            trace(key)
            return dict(id=key, accepted=False)

        with (
            TemporaryDirectory() as tmp,
            patch.object(study, "trace", trace),
            patch.object(study, "spacing", reject),
        ):
            with self.assertRaisesRegex(ValueError, "INSUFFICIENT_CALIBRATION"):
                study.calibrate(Path(tmp))
        self.assertEqual(set(used), allowed)

    def test_no_absolute_field_claim(self):
        self.assertEqual(
            a.read(DATA / "measured/score.json")["physical_threshold"], "UNDETERMINED"
        )
        from pic_models import source

        with self.assertRaisesRegex(ValueError, "NO_PHASE"):
            source.authorize(
                a.read(DATA / "instruments/inspection.json"), "complex_field"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
