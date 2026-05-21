"""Dependency boundary policy documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_dependency_boundary_policy_docs_exist_and_keep_defaults_clean():
    for name in ["dependency_boundary_policy.md", "dependency_boundary_policy.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "0.9.0rc9.dev0" in text
        assert "external solvers" in text or "外部 solver" in text
        assert "external LLM" in text or "外部 LLM" in text
        assert "proprietary" in text
        assert "frontend" in text
        assert "PyPI" in text
        assert "does not upload" in text or "不会 upload" in text
        assert "does not imply solver availability" in text or "不代表 solver 可用" in text
        assert "runtime_compatibility_matrix.md" in text
        assert "clean_install_matrix.md" in text
        assert "audit_runtime_environment.py" in text
        assert "audit_clean_install_matrix.sh" in text
