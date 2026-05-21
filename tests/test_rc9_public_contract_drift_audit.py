"""rc9 public contract drift audit checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_public_contract_drift_audit_records_post_freeze_changes():
    path = ROOT / "docs" / "rc9_public_contract_drift_audit.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Current public prerelease: v0.9.0rc8",
        "Current main development version: 0.9.0rc9.dev0",
        "v1.0 public contract freeze: approved",
        "Backend evidence APIs",
        "Application domain APIs",
        "Validation maturity APIs",
        "calculators and diagnostics APIs",
    ]:
        assert phrase in text


def test_rc9_public_contract_drift_audit_does_not_auto_expand_contract():
    text = (ROOT / "docs" / "rc9_public_contract_drift_audit.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "Do not expand the frozen v1.0 contract automatically",
        "Keep `api_contract_version` unchanged",
        "Keep PyPI and v1.0 decisions separately gated",
        "Fixture stability does not equal v1.0 public contract",
        "docs/api_change_governance.md",
        "docs/api_contract_promotion_workflow.md",
        "docs/api_contract_promotion_review.md",
        "docs/candidate_api_decision_matrix.md",
        "no new frozen promotions",
        "Future promotion requires an explicit promotion",
    ]:
        assert phrase in text
