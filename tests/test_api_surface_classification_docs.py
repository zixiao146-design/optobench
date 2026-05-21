"""API surface classification documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_surface_classification_docs_exist_and_classify_surfaces():
    en = ROOT / "docs" / "api_surface_classification.md"
    zh = ROOT / "docs" / "api_surface_classification.zh-CN.md"
    assert en.exists()
    assert zh.exists()

    text = en.read_text(encoding="utf-8")
    for phrase in [
        "Frozen / v1.0 Public Contract",
        "Candidate-stable",
        "Preview / rc9 Evolving",
        "Maintainer-evidence / Governance Surface",
        "Explicitly Not Public Contract",
        "Post-freeze `/api/*` additions are not automatically frozen",
        "application-domain benchmark endpoints",
        "optional solver readiness and evidence endpoints",
    ]:
        assert phrase in text

    zh_text = zh.read_text(encoding="utf-8")
    for phrase in [
        "Frozen / v1.0 Public Contract",
        "Candidate-stable",
        "Preview / rc9 Evolving",
        "Maintainer-evidence / Governance Surface",
        "Explicitly Not Public Contract",
        "不会自动成为 v1.0 frozen public",
    ]:
        assert phrase in zh_text


def test_preview_apis_are_not_treated_as_frozen():
    text = (ROOT / "docs" / "api_surface_classification.md").read_text(
        encoding="utf-8"
    )
    assert "Preview API stability is fixture-backed" in text
    assert "not equivalent to v1.0 public-contract freeze" in text
    assert "scripts/check_api_surface_classification.py" in text

