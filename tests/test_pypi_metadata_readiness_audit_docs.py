"""PyPI metadata readiness audit documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_pypi_metadata_readiness_audit_docs_exist_and_defer_uploads():
    for name in ["pypi_metadata_readiness_audit.md", "pypi_metadata_readiness_audit.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "optical-spec-agent" in text
        assert "0.9.0rc9.dev0" in text
        assert "PyPI" in text
        assert "not published" in text or "未发布" in text
        assert "Upload command authorized: no" in text or "上传命令授权：否" in text
        assert "Keep PyPI deferred" in text or "保持 PyPI deferred" in text
        assert "README" in text
        assert "License" in text or "License" in text
        assert "Console script" in text or "Console script" in text
        assert "dependency" in text.lower() or "依赖" in text
        assert "runtime_compatibility_matrix.md" in text
        assert "clean_install_matrix.md" in text
        assert "audit_runtime_environment.py" in text
        assert "audit_clean_install_matrix.sh" in text
