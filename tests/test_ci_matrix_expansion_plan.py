"""CI matrix expansion plan documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ci_matrix_expansion_plan_docs_exist_and_list_phases():
    for name in ["ci_matrix_expansion_plan.md", "ci_matrix_expansion_plan.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "Keep current CI and strengthen docs/guards",
            "Add Python version matrix on Linux",
            "Add macOS CI for Python package smoke",
            "Add clean install matrix in CI",
            "Consider Windows",
            "Keep optional solver execution manual-only",
            "Approval needed",
        ]:
            assert phrase in text
        assert "explicit" in text
        assert "Do not expand the CI matrix yet" in text or "暂不扩展 CI matrix" in text


def test_ci_matrix_expansion_plan_keeps_solver_manual_only():
    text = (ROOT / "docs" / "ci_matrix_expansion_plan.md").read_text(encoding="utf-8")
    assert "Keep optional solver execution manual-only" in text
    assert "separate solver execution approval" in text
    assert "does not modify GitHub Actions" in text

