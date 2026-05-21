"""Preview API policy checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_preview_api_policy_docs_exist_and_keep_preview_boundaries():
    en = ROOT / "docs" / "preview_api_policy.md"
    zh = ROOT / "docs" / "preview_api_policy.zh-CN.md"
    assert en.exists()
    assert zh.exists()

    text = en.read_text(encoding="utf-8")
    for phrase in [
        "Preview APIs may change before v1.0 unless explicitly promoted",
        "Fixture coverage is regression evidence, not a public-contract freeze",
        "Evidence and governance endpoints are maintainer-facing",
        "PyPI publication does not imply preview API freeze",
        "Preview APIs do not imply production-grade physical validation",
    ]:
        assert phrase in text

    zh_text = zh.read_text(encoding="utf-8")
    for phrase in [
        "Preview APIs 在 v1.0 之前可能变化",
        "PyPI publication 不意味着 preview API freeze",
        "不会运行 solver",
    ]:
        assert phrase in zh_text

