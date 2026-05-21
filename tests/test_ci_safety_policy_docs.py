"""CI safety policy documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ci_safety_policy_docs_exist_and_block_default_side_effects():
    for name in ["ci_safety_policy.md", "ci_safety_policy.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        assert "must not" in text
        assert "upload TestPyPI or PyPI" in text
        assert "create or move git tags" in text
        assert "create or modify GitHub releases" in text
        assert "run optional solver benchmarks" in text
        assert "OSA_RUN_OPTIONAL_*_VALIDATION=1" in text
        assert "Trusted Publishing workflows remain manual-only" in text
        assert "GitHub Actions failures should be handled by fixing CI" in text
        assert "python scripts/check_ci_coverage_status.py" in text
        assert "ubuntu-latest / Python 3.11" in text
        assert "do not expand the actual GitHub Actions matrix" in text or "不扩展实际\nGitHub Actions matrix" in text
