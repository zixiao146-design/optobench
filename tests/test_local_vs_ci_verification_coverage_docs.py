"""Local-vs-CI coverage matrix documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_local_vs_ci_verification_coverage_docs_exist_and_cover_key_checks():
    for name in [
        "local_vs_ci_verification_coverage.md",
        "local_vs_ci_verification_coverage.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "pytest",
            "python -m build",
            "make check",
            "quality gates",
            "packaging metadata audit",
            "package contents audit",
            "runtime environment audit",
            "clean install matrix",
            "API fixtures",
            "API smoke",
            "backend evidence invariants",
            "frozen surface compatibility",
            "API surface classification",
            "optional solver wrapper default no-execute",
            "frontend typecheck/build",
            "visual smoke",
        ]:
            assert phrase in text
        assert "historical/manual opt-in only" in text
        assert "Default CI does not execute solvers" in text or "默认 CI 不执行 solver" in text
        assert "manual and separately approved" in text
        assert "validation/ci_coverage_status.json" in text
        assert "python scripts/check_ci_coverage_status.py" in text
        assert "ubuntu-latest" in text
        assert "Python 3.11" in text
