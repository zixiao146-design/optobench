"""Solver evidence immutability policy checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_solver_evidence_immutability_policy_docs_exist():
    for name in [
        "solver_evidence_immutability_policy.md",
        "solver_evidence_immutability_policy.zh-CN.md",
    ]:
        assert (ROOT / "docs" / name).exists()


def test_solver_evidence_immutability_policy_protects_history_and_elmer():
    text = (ROOT / "docs" / "solver_evidence_immutability_policy.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Optional solver evidence records are historical facts",
        "Do not change executed/passed/reviewed/accepted status without a new review record",
        "Reruns require a new solver-specific approval record",
        "Reruns require a new evidence record",
        "Reruns require a new review decision",
        "Elmer remains deferred and is not Level 3",
        "Do not mark Elmer Level 3 without an actual validation path",
        "Default tests, smoke scripts, release checks, quality gates, and API fixtures must not execute solvers",
        "production-grade physical validation",
        "formal convergence proof",
        "optical correctness",
    ]:
        assert phrase in text

