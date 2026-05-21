"""CI/platform compatibility matrix documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ci_platform_compatibility_matrix_docs_exist_and_bound_claims():
    for name in [
        "ci_platform_compatibility_matrix.md",
        "ci_platform_compatibility_matrix.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "Current public prerelease: v0.9.0rc8" in text
        assert "0.9.0rc9.dev0" in text
        assert "CI Workflow Inventory" in text or "CI Workflow 清单" in text
        assert "ci.yml" in text
        assert "release-dry-run.yml" in text
        assert "testpypi-trusted-publish.yml" in text
        assert "Linux" in text
        assert "macOS" in text
        assert "Windows" in text
        assert "not currently covered" in text
        assert "Python 3.11" in text
        assert "requires-python >=3.11" in text
        assert "Do not overclaim untested Python versions" in text
        assert "must not execute optional solvers by default" in text
        assert "must not upload TestPyPI or PyPI by default" in text
        assert "CI coverage decision matrix" in text
        assert "python scripts/check_ci_coverage_status.py" in text
        assert "optional solver CI" in text
