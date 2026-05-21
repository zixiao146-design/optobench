"""API contract promotion review documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_contract_promotion_review_docs_exist_and_reject_auto_promotion():
    combined = ""
    for rel in [
        "docs/api_contract_promotion_review.md",
        "docs/api_contract_promotion_review.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists(), rel
        combined += path.read_text(encoding="utf-8")
    for phrase in [
        "No automatic promotion",
        "Fixture stability alone is not enough",
        "PyPI publication does not imply promotion",
        "No endpoint promoted to frozen in this review",
        "Keep existing frozen surface unchanged",
        "Keep candidate-stable APIs candidate-stable",
        "Keep preview APIs preview",
        "Keep governance/evidence APIs maintainer-facing",
    ]:
        assert phrase in combined


def test_api_contract_promotion_review_explicitly_keeps_governance_non_frozen():
    text = (ROOT / "docs" / "api_contract_promotion_review.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Backend evidence/governance endpoints",
        "Optional solver readiness/evidence endpoints",
        "Application domain benchmark endpoints",
        "Raw adapter preview internals",
        "Generated solver artifact details",
        "Frontend layout",
        "No production-grade validation claim",
        "No formal convergence proof claim",
        "No optical correctness claim",
    ]:
        assert phrase in text

