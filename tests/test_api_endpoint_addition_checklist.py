"""API endpoint addition checklist checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_endpoint_addition_checklist_docs_exist_and_cover_required_fields():
    for rel in [
        "docs/api_endpoint_addition_checklist.md",
        "docs/api_endpoint_addition_checklist.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "Endpoint path",
            "Method",
            "Request model",
            "Response model",
            "Classification bucket",
            "Fixture path",
            "Safety flags",
            "No solver execution by default",
            "No upload/tag/release behavior",
            "No production-grade claim",
            "No formal convergence proof claim",
            "No optical correctness claim",
            "Public contract impact",
            "API version impact",
            "Maintainer approval needed? yes/no",
            "Tests added",
            "Smoke coverage added? yes/no",
        ]:
            assert phrase in text

