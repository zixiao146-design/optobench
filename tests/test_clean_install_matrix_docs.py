"""Clean install matrix documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_clean_install_matrix_docs_exist_and_cover_install_paths():
    for name in ["clean_install_matrix.md", "clean_install_matrix.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "0.9.0rc9.dev0" in text
        assert "Source checkout editable install" in text
        assert "Wheel install" in text
        assert "sdist install" in text
        assert "API import smoke" in text
        assert "CLI smoke" in text
        assert "Examples smoke" in text
        assert "Frontend local dev separate" in text
        assert "Optional solver env separate" in text
        assert "Clean Python install should not run solvers" in text
        assert "Wheel/sdist smoke should not run" in text
        assert "PyPI publication remains deferred" in text
        assert "solver" in text.lower()
