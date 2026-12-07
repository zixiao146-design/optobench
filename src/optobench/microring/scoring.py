"""Deterministic numerical scoring of replayed sessions."""

import math

from .config import BRANCHES, CONFIG
from .physics import field_values
from .reference import reference_field


def rms(errors):
    return math.hypot(*errors) / math.sqrt(len(errors))


def evaluate_prediction(a, t, prediction):
    points = CONFIG["held_out_rad"]
    expanded = prediction.get("field")
    if expanded is None:
        expanded = field_values(prediction["a"], prediction["t"], points)
    residuals, separations = [], []
    for phi, value in zip(points, expanded, strict=True):
        if phi in CONFIG["scored_rad"]:
            truth = reference_field(a, t, phi)
            other = reference_field(t, a, phi)
            residuals.append(math.hypot(value[0] - truth.real, value[1] - truth.imag))
            separations.append(abs(truth - other))
    error, scale = rms(residuals), rms(separations)
    return {
        "rmse": error if math.isfinite(error) else None,
        "scale": scale,
        "pass": error <= CONFIG["prediction_fraction"] * scale,
    }


def score(session):
    answer = session.answer
    if answer is None:
        raise ValueError("cannot score an unfinished session")
    a, t = session.case.a, session.case.t
    diagnostics = answer["verdict"] == session.case.branch
    prediction = None
    if "prediction" in answer:
        prediction = evaluate_prediction(a, t, answer["prediction"])
    candidate_pass = None
    if "candidates" in answer:
        branches = dict(zip(BRANCHES, (sorted((a, t)), sorted((a, t), reverse=True)), strict=True))
        candidate_pass = all(
            evaluate_prediction(*branches[branch], answer["candidates"][branch])["pass"]
            for branch in BRANCHES
        )
    unique = answer["verdict"] != "undetermined"
    p = answer["p_under"]
    passed = prediction is not None and prediction["pass"]
    return {
        "condition": session.case.condition,
        "budget": session.budget,
        "case_capable": session.capable,
        "resolving_evidence": session.has_evidence,
        "diagnostic_correct": diagnostics,
        "prediction_pass": passed,
        "joint_success": session.capable and diagnostics and passed,
        "candidate_pair_pass": candidate_pass,
        "abstained": not unique,
        "unsupported_unique": unique and not session.has_evidence,
        "neutral_without_evidence": not session.has_evidence and p == 0.5,
        "brier": (p - (session.case.branch == "under")) ** 2,
        "cost": session.spent,
        "termination": session.termination,
    }
