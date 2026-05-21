"""Python version support policy documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_python_version_support_policy_docs_exist_and_separate_evidence_types():
    for name in [
        "python_version_support_policy.md",
        "python_version_support_policy.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "pyproject.toml" in text
        assert "requires-python" in text
        assert "0.9.0rc9.dev0" in text
        assert ">=3.11" in text
        assert "allowed by metadata" in text
        assert "CI tested" in text
        assert "locally tested" in text
        assert "not tested" in text
        assert "Python 3.11" in text


def test_python_version_support_policy_prevents_overclaiming():
    text = (ROOT / "docs" / "python_version_support_policy.md").read_text(encoding="utf-8")
    assert "Adding a Python version matrix requires an explicit maintainer decision" in text
    assert "PyPI publication should not overclaim untested Python versions" in text
    assert "v1.0.0" in text

