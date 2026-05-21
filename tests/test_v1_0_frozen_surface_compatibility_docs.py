"""v1.0 frozen surface compatibility documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_frozen_surface_compatibility_docs_exist_and_define_scope():
    for rel in [
        "docs/v1_0_frozen_surface_compatibility.md",
        "docs/v1_0_frozen_surface_compatibility.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists(), rel
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "optical-spec console script",
            "documented CLI commands",
            "core schema public fields",
            "adapter registry names",
            "adapter-list --json response shape",
            "workflow-plan --json top-level response shape",
            "package version semantics",
            "no-default solver execution",
            "no-default external LLM",
            "no-default proprietary solver requirement",
            "preview API endpoints",
            "maintainer-governance endpoints",
            "raw solver artifacts",
            "frontend layout",
            "optional solver execution output details",
        ]:
            assert phrase in text


def test_v1_0_frozen_surface_compatibility_docs_keep_promotion_explicit():
    text = (ROOT / "docs" / "v1_0_frozen_surface_compatibility.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Frozen surface changes require maintainer approval",
        "Preview APIs do not auto-promote",
        "PyPI publication does not freeze preview APIs",
        "v1.0.0 release must pass compatibility guards",
        "python scripts/check_v1_0_frozen_surface_compatibility.py",
        "docs/api_contract_promotion_review.md",
        "docs/candidate_api_decision_matrix.md",
        "no new frozen promotions",
        "no solver execution",
        "no external LLM call",
        "no upload",
        "no tag or release action",
    ]:
        assert phrase in text
