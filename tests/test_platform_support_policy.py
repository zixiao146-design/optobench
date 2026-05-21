"""Platform support policy documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_platform_support_policy_docs_exist_and_bound_claims():
    for name in ["platform_support_policy.md", "platform_support_policy.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "Linux CI coverage currently exists" in text
        assert "ubuntu-latest / Python 3.11" in text
        assert "macOS local maintainer evidence exists" in text
        assert "Windows coverage is not currently guaranteed" in text
        assert "deferred" in text
        assert "Optional solver platform support" in text or "Optional solver platform" in text
        assert "Elmer remains deferred and not Level 3" in text


def test_platform_support_policy_requires_explicit_expansion_decision():
    text = (ROOT / "docs" / "platform_support_policy.md").read_text(encoding="utf-8")
    assert "Future Windows/macOS CI expansion requires an explicit maintainer decision" in text
    assert "PyPI publication" in text
    assert "would not imply Windows support" in text
