"""API contract promotion decision template checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_contract_promotion_decision_template_exists_and_has_required_fields():
    path = (
        ROOT
        / "docs"
        / "api_change_requests"
        / "api_contract_promotion_decision_template.md"
    )
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    for phrase in [
        "Endpoint/surface",
        "Current classification",
        "Proposed classification",
        "Promotion reason",
        "Compatibility evidence",
        "Fixture evidence",
        "Docs evidence",
        "Maintainer decision",
        "Approval status",
        "Effective version",
        "Migration notes",
        "PyPI implication",
        "v1.0 public contract impact",
        "`api_contract_version` impact",
    ]:
        assert phrase in text
