"""Runtime compatibility matrix documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_runtime_compatibility_matrix_docs_exist_and_bound_claims():
    for name in ["runtime_compatibility_matrix.md", "runtime_compatibility_matrix.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "Current public prerelease: v0.9.0rc8" in text
        assert "0.9.0rc9.dev0" in text
        assert "pyproject.toml" in text
        assert ">=3.11" in text
        assert "Compatibility claims should stay limited" in text
        assert "Default install guarantees" in text
        assert "No external solver required" in text
        assert "No external LLM required" in text
        assert "No proprietary solver required" in text
        assert "No frontend build required" in text
        assert "osa-solvers" in text
        assert "Elmer" in text
        assert "Do not publish PyPI yet" in text
        assert "CI" not in text or "Python" in text
