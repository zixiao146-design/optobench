"""CI coverage decision matrix documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ci_coverage_decision_matrix_docs_exist_and_record_current_state():
    for name in ["ci_coverage_decision_matrix.md", "ci_coverage_decision_matrix.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "Current public prerelease: v0.9.0rc8" in text
        assert "Current main development version: 0.9.0rc9.dev0" in text
        assert "Automatic CI coverage: ubuntu-latest / Python 3.11" in text
        assert "Local maintainer evidence: macOS" in text
        assert "Windows: not currently covered / deferred" in text
        assert "PyPI: not published" in text


def test_ci_coverage_decision_matrix_records_recommendations_and_boundaries():
    text = (ROOT / "docs" / "ci_coverage_decision_matrix.md").read_text(encoding="utf-8")
    for phrase in [
        "Keep current Linux/Python 3.11 CI",
        "Add Python version matrix",
        "Add macOS CI",
        "Add Windows CI",
        "Add clean install matrix to CI",
        "Add optional solver CI",
        "Add TestPyPI/PyPI workflows",
        "candidate for future decision",
        "manual only, separately approved",
        "No optional solver execution",
        "TestPyPI upload",
        "PyPI publication",
    ]:
        assert phrase in text


def test_ci_coverage_decision_matrix_keeps_solver_ci_and_publication_separate():
    text = (ROOT / "docs" / "ci_coverage_decision_matrix.md").read_text(encoding="utf-8")
    assert "Add optional solver CI | no, keep manual opt-in only" in text
    assert "Add TestPyPI/PyPI workflows | manual only, separately approved" in text
    assert "does not expand the actual GitHub Actions matrix" in text

