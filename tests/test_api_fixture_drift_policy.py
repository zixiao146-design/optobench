"""API fixture drift policy checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_fixture_drift_policy_docs_exist():
    for name in ["api_fixture_drift_policy.md", "api_fixture_drift_policy.zh-CN.md"]:
        assert (ROOT / "docs" / name).exists()


def test_api_fixture_drift_policy_documents_fixture_rules():
    text = (ROOT / "docs" / "api_fixture_drift_policy.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "API fixtures are backend regression evidence",
        "examples/api/frontend_fixture_manifest.json",
        "python scripts/check_api_fixtures.py",
        "python scripts/check_backend_evidence_invariants.py",
        "python scripts/check_api_surface_classification.py",
        "Fixture updates must not hide PyPI publication",
        "Fixture updates must not hide TestPyPI upload authorization",
        "Fixture updates must not hide tag or GitHub release authorization",
        "Fixture updates must not hide solver execution state changes",
        "No frontend UI change is required",
        "candidate-stable to preview",
        "does not require network access",
    ]:
        assert phrase in text
