"""Readers accept only purchased coordinates, readouts and public instrument settings."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import expit

from benchmarks.microring_v02.methods import fit
from evaluations.microring_real_chips.observations import morphology
from evaluations.microring_evidence_controls.rules import features, decide
from evaluations.microring_qwen.messages import evidence, ORIGINAL

CFG = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / "microring_evidence_controls/results/design/plan.json"
    ).read_text()
)["rule"]


def frozen_reader(opening):
    # Actual R1 Rold pipeline with normalization monitor. No model client is created.
    start = opening["start"]
    try:
        candidates = SimpleNamespace(fits=fit(start), scalar=False)
        table = evidence(start, {}, candidates, ORIGINAL, False)
        view = dict(start=start, paid={}, supplement=table)
        verdict = decide(features(view, CFG["exponent"], CFG["cv_weight"]), "Rold", CFG)
        return {
            "r1_alarm": int(verdict["model"] == "mismatch"),
            "r1_p": verdict["p_under"],
            "r1_unique": int(verdict["verdict"] != "undetermined"),
        }
    except (ValueError, RuntimeError, FloatingPointError, np.linalg.LinAlgError) as exc:
        return dict(r1_alarm=-1, r1_p=0.5, r1_unique=0, r1_error=str(exc))


def predict(x, y, sigma, test):
    """Frozen v0.2 optimizer. Compare the lower RSS of the two signed doublet fits to the single fit."""
    start = dict(
        initial=dict(x=x, values=y), instrument=dict(power_floor=0.0, power_sigma=sigma)
    )
    try:
        c = fit(start)
        single = c[0]
        double = max(c[2:], key=lambda v: v.log_weight)
        delta = 2 * (double.log_weight - single.log_weight)
        chosen = double if delta > 10 else single
        pred = np.maximum(0.0, chosen.predict_power(test))
        if not np.isfinite(pred).all() or not np.isfinite(delta):
            raise ValueError("nonfinite fit")
        return (
            dict(
                alarm=int(delta > 10),
                bic_delta=delta,
                fit_error="",
                fit_width=chosen.params[0],
                single_chi2=-2 * single.log_weight,
                double_chi2=-2 * double.log_weight - np.log(len(x)),
                fit_split=2 * chosen.split,
            ),
            pred,
            (single, double),
        )
    except (ValueError, RuntimeError, FloatingPointError, np.linalg.LinAlgError) as exc:
        return dict(alarm=-1, fit_error=str(exc)), None, None


def shape(x, y):
    result = morphology(x, y)["two_valleys"]
    return -1 if result is None else int(result)


def deletion(x, y, initial):
    return sum(
        shape(np.delete(x, i), np.delete(y, i)) == initial for i in range(len(x))
    )


def direction(z, known):
    # Conservative ternary rule with no access to the true field amplitude.
    if not known:
        return 0, 0.5
    return (int(np.sign(z)) if abs(z) >= 0.05 else 0), float(expit(2 * z / 0.025))
