"""API promotion readiness checklist checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_promotion_readiness_checklist_docs_exist_and_cover_requirements():
    combined = ""
    for rel in [
        "docs/api_promotion_readiness_checklist.md",
        "docs/api_promotion_readiness_checklist.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists(), rel
        combined += path.read_text(encoding="utf-8")
    for phrase in [
        "Stable request model",
        "Stable response model",
        "Fixture history",
        "Docs complete",
        "Backward compatibility assessment",
        "Safety flags stable",
        "No known drift",
        "User-facing need",
        "Maintainer approval",
        "Release notes impact",
        "API contract version impact",
        "PyPI implication reviewed",
        "Migration plan if needed",
    ]:
        assert phrase in combined


def test_api_promotion_readiness_checklist_keeps_promotion_explicit():
    text = (ROOT / "docs" / "api_promotion_readiness_checklist.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Promotion is never automatic",
        "API fixture stability alone is not enough",
        "PyPI publication does not imply promotion",
        "Frozen promotion requires an explicit maintainer decision",
    ]:
        assert phrase in text

