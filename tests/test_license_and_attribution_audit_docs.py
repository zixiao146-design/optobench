"""License and attribution audit documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_license_and_attribution_audit_docs_exist_and_keep_solvers_unbundled():
    for name in ["license_and_attribution_audit.md", "license_and_attribution_audit.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "MIT" in text
        assert "LICENSE" in text
        assert "not bundled" in text or "不被 bundled" in text
        assert "not required by default" in text or "不是默认依赖" in text
        assert "proprietary" in text
        assert "frontend" in text
        assert "PyPI" in text
        assert "does not authorize" in text or "不授权" in text
