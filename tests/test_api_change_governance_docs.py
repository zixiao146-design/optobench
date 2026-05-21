"""API change governance documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_change_governance_docs_exist_and_cover_change_types():
    combined = ""
    for rel in ["docs/api_change_governance.md", "docs/api_change_governance.zh-CN.md"]:
        path = ROOT / rel
        assert path.exists()
        combined += path.read_text(encoding="utf-8")
    normalized = combined.lower()
    for phrase in [
        "prevent public contract drift",
        "add endpoint",
        "remove endpoint",
        "change request model",
        "change response model",
        "change classification bucket",
        "promote preview to candidate-stable",
        "promote candidate-stable to frozen",
        "deprecate endpoint",
        "rename endpoint",
    ]:
        assert phrase in normalized


def test_api_change_governance_requires_endpoint_review_and_no_auto_promotion():
    text = (ROOT / "docs" / "api_change_governance.md").read_text(encoding="utf-8")
    normalized = text.lower()
    for phrase in [
        "Endpoint path",
        "HTTP method",
        "Classification bucket",
        "API fixture decision",
        "Release/PyPI implication",
        "whether it affects the v1.0 frozen contract",
        "Maintainer approval",
        "No automatic promotion to frozen",
        "api_contract_promotion_review.md",
        "candidate_api_decision_matrix.md",
        "api_promotion_readiness_checklist.md",
    ]:
        assert phrase.lower() in normalized
