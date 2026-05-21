"""API contract promotion workflow checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_contract_promotion_workflow_docs_exist_and_define_levels():
    combined = ""
    for rel in [
        "docs/api_contract_promotion_workflow.md",
        "docs/api_contract_promotion_workflow.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists()
        combined += path.read_text(encoding="utf-8")
    for phrase in [
        "Preview -> candidate-stable",
        "Candidate-stable -> frozen",
        "Frozen -> breaking-change policy",
        "Maintainer approval",
        "api_contract_version",
        "Promotion is never automatic",
        "PyPI publication does not imply promotion",
    ]:
        assert phrase in combined


def test_api_contract_promotion_workflow_requires_frozen_review():
    text = (ROOT / "docs" / "api_contract_promotion_workflow.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Explicit maintainer approval",
        "v1.0 public contract impact review",
        "Migration risk review",
        "Backwards compatibility review",
        "Release notes update",
        "API fixture stability alone is not sufficient",
        "docs/api_contract_promotion_review.md",
        "docs/candidate_api_decision_matrix.md",
        "docs/api_promotion_readiness_checklist.md",
        "no new frozen promotions",
    ]:
        assert phrase in text
