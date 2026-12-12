"""Numerical regression on public, explicitly constructed R3 controls (no additional devices)."""

import json
import math
from unittest import TestCase

import numpy as np
from scipy.integrate import quad

from evaluations.microring_observability_r2.reader import frozen_reader
from .baselines import ACTIONS, direction, evaluate, predict, retain, r1_decision, tool
from .fitting import FAMILIES, TEST, cache_fit, fields, response


def params(family, c=0.4):
    return [0.027, c, -0.013, 1.01, 0.05] + {
        "single": [],
        "split": [0.06],
        "neighbor": [0.033, 0.5, 0.11],
    }[family]


def example(family="single", c=0.4, kind="gaussian", resolution=0.0125):
    x = np.linspace(-0.32, 0.32, 49)
    y = response(family, params(family, c), x, resolution, kind)[0]
    return dict(
        x=x.tolist(),
        y=y.tolist(),
        sigma=0.003,
        lsb=0.002,
        resolution=resolution,
        response=kind,
        phase="none",
        field=None,
        field_x=None,
        reference=None,
        field_sigma=0.02,
    )


class TestPublicFits(TestCase):
    def test_jacobian(self):
        for family in FAMILIES:
            p = np.asarray(params(family, -0.4))
            for kind in ("gaussian", "boxcar"):

                def power(v):
                    return response(family, v, TEST, 0.0125, kind)[0]

                jac = response(family, p, TEST, 0.0125, kind)[1]
                finite = np.column_stack(
                    [
                        (power(p + d) - power(p - d)) / 2e-7
                        for d in np.eye(len(p)) * 1e-7
                    ]
                )
                np.testing.assert_allclose(jac, finite, rtol=1e-6, atol=1e-7)

    def test_analytic_limits(self):
        x = np.linspace(-0.32, 0.32, 1001)
        p = params("single")
        h = fields("single", p, x)[0]
        # Independent hyperbolic single-ring power formula.
        w, c, z = p[:3]
        phase = np.sin(0.5 * (x - z)) ** 2
        exact = (np.sinh(0.5 * w * c) ** 2 + phase) / (np.sinh(0.5 * w) ** 2 + phase)
        np.testing.assert_allclose(abs(h) ** 2, exact, rtol=0, atol=1e-12)
        np.testing.assert_array_equal(h, fields("split", p + [0.0], x)[0])
        v, d, b = params("neighbor")[5:]
        # Same-bus two-mode passivity, checked using the admittance form.
        s = w * (1 - c) / (w * (1 + c) + 2j * (x - z)) + v * (1 - d) / (
            v * (1 + d) + 2j * (x - b)
        )
        neighbor = fields("neighbor", params("neighbor"), x)[0]
        np.testing.assert_allclose(neighbor, (1 - s) / (1 + s), atol=1e-14, rtol=0)
        self.assertLessEqual(float(np.max(abs(neighbor))), 1 + 1e-14)

    def test_integrated_center_power(self):
        w = 0.0075

        def power(x):
            y = math.sin(0.5 * x) ** 2
            return y / (math.sinh(0.5 * w) ** 2 + y)

        for width in (0.005, 0.0125, 0.025):
            for kind in ("gaussian", "boxcar"):
                got = response(
                    "single", [w, 0.0, 0.0, 1.0, 0.0], np.zeros(1), width, kind
                )[0][0]
                sig = width / math.sqrt(8 * math.log(2))
                if kind == "gaussian":
                    check = quad(
                        lambda t: power(sig * t) * math.exp(-0.5 * t * t), -10, 10
                    )[0] / math.sqrt(2 * math.pi)
                else:
                    check = quad(lambda t: power(width * t), -0.5, 0.5)[0]
                self.assertLess(abs(check - got), 0.0001)

    def test_clear_controls(self):
        for family in FAMILIES:
            for signed in (-0.4, 0.4):
                for kind in ("gaussian", "boxcar"):
                    packet = evaluate(example(family, signed, kind))
                    self.assertEqual(packet["arms"]["B5"]["mechanisms"], [family])
                    self.assertEqual(packet["arms"]["B6"]["mechanisms"], [family])
                    self.assertLess(packet["fits"][family]["chi2"], 1.0e-6)
                    self.assertEqual(
                        packet["arms"]["B6"]["branch"],
                        "both" if family == "single" else "na",
                    )
                    self.assertEqual(set(packet["arms"]), {f"B{i}" for i in range(7)})
                    json.dumps(packet, allow_nan=False)

    def test_strict_public_observation(self):
        obs = example()
        a = evaluate(obs)
        reordered = {**obs, "x": obs["x"][::-1], "y": obs["y"][::-1]}
        counter = cache_fit.cache_info()
        b = evaluate(
            dict(
                reordered,
                kind="neighbor",
                split=1,
                hidden_parameter=931,
                id="irrelevant",
            )
        )
        self.assertEqual(cache_fit.cache_info().hits, counter.hits + 1)
        self.assertEqual(a, b)
        a["fits"]["single"]["par"][0] = 1.0e8
        self.assertEqual(evaluate(obs), b)
        for bad in (
            dict(x=[0.0] * 49),
            dict(y=[np.nan] * 49),
            dict(response="other"),
            dict(sigma=-0.01),
        ):
            with self.assertRaises(ValueError):
                evaluate({**obs, **bad})

    def test_legacy_bridge_and_tools(self):
        obs = example("split")
        pack = evaluate(obs)
        legacy = pack["legacy"]
        self.assertEqual(len(legacy["rows"]), 4)
        self.assertEqual(
            r1_decision(legacy), r1_decision(dict(legacy, rows=legacy["rows"][::-1]))
        )
        start = dict(
            initial=dict(channel="power", x=obs["x"], values=obs["y"]),
            instrument=dict(
                phase_coherent=False,
                ref_std=[0.75, 0.55],
                ref_mean=[0.0, 0.0],
                reference_link="unavailable",
                power_floor=0.0,
                power_sigma=math.hypot(obs["sigma"], obs["lsb"] / math.sqrt(12)),
            ),
        )
        old = frozen_reader(dict(start=start))
        self.assertEqual(old["r1_alarm"], int(pack["arms"]["B2"]["adequate"] == "no"))
        self.assertEqual(pack["arms"]["B2"]["mechanisms"], [])
        self.assertIsNone(pack["arms"]["B2"]["shape"])
        for action in ACTIONS:
            result = tool(obs, pack, action)
            json.dumps(result, allow_nan=False)
        with self.assertRaises(ValueError):
            tool(obs, pack, "read_more")
        diff = tool(obs, pack, "compare")["single-split"]["bic"]
        self.assertAlmostEqual(
            diff, pack["fits"]["single"]["bic"] - pack["fits"]["split"]["bic"], places=4
        )
        for family, row in pack["evidence"].items():
            self.assertEqual(row["n"], len(obs["x"]))
            self.assertEqual(row["k"], len(pack["fits"][family]["par"]))
            self.assertAlmostEqual(
                row["chi2"] + row["k"] * math.log(row["n"]), row["bic"], places=3
            )
            measured = np.interp(row["positions"], obs["x"], obs["y"])
            np.testing.assert_allclose(
                np.array(row["pred"]) + row["residual"], measured, atol=4.0e-6, rtol=0
            )

    def test_branch_reference_and_equal_predictions(self):
        obs = example()
        self.assertEqual(
            direction(dict(obs, phase="unknown", field=[0.6, 0.0])), ("both", 0.5)
        )
        self.assertEqual(
            direction(dict(obs, phase="known", field=[0.0, 0.5])), ("both", 0.5)
        )
        self.assertEqual(
            direction(dict(obs, phase="known", field=[0.039, 0]))[0], "both"
        )
        self.assertEqual(
            direction(dict(obs, phase="known", field=[0.04, 0]))[0], "under"
        )
        self.assertEqual(
            direction(
                dict(obs, phase="shared", field=[0.0, 0.4], reference=[0.0, -1.0])
            )[0],
            "over",
        )
        self.assertEqual(
            direction(
                dict(obs, phase="shared", field=[0.0, 0.4], reference=[0.0, 0.0])
            ),
            ("both", 0.5),
        )
        packet = evaluate(obs)
        oracle = dict(mechanisms=["single"], adequate="yes")
        by_branch = [
            predict(obs, packet, dict(oracle, branch=b))
            for b in ("under", "over", "both")
        ]
        self.assertEqual(len(by_branch[2]["power"]), 97)
        self.assertEqual(by_branch[0]["power"], by_branch[1]["power"])
        a, b, mid = [np.array(v["complex"]) for v in by_branch]
        self.assertGreater(np.max(abs(a - b)), 0.4)
        np.testing.assert_allclose(mid, 0.5 * (a + b))
        answers = [
            dict(oracle, branch="na", mechanisms=m)
            for m in (["single", "split"], ["split", "single"])
        ]
        self.assertEqual(*[predict(obs, packet, answer) for answer in answers])

    def test_bic_ties(self):
        fits = {
            f: dict(bic=x) for f, x in zip(FAMILIES, (15.0, 12.0, 15.001), strict=True)
        }
        self.assertEqual(retain(fits), ["single", "split"])
