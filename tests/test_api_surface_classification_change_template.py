"""API surface classification change request template checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_surface_classification_change_template_exists_and_covers_review_fields():
    path = ROOT / "docs/api_change_requests/api_surface_classification_change_template.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    for phrase in [
        "Change title",
        "Endpoint path",
        "Current classification",
        "Proposed classification",
        "Rationale",
        "Compatibility impact",
        "Fixtures affected",
        "Docs affected",
        "Release notes impact",
        "PyPI/v1.0 impact",
        "Maintainer decision",
        "Approval status",
    ]:
        assert phrase in text
