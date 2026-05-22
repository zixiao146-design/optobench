"""rc9/v1 go/no-go review template checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_go_no_go_review_templates_exist_and_include_decisions():
    for name in [
        "rc9_v1_go_no_go_review_template.md",
        "rc9_v1_go_no_go_review_template.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "Review Date",
            "Reviewed Readiness Suite Report",
            "rc9 Release Draft Decision",
            "PyPI Decision",
            "v1.0 Planning Decision",
            "Remaining Blockers",
            "Approval Status",
            "Explicit Non-approvals",
            "Maintainer Signature",
            "Maintainer name",
            "docs/rc9_v1_readiness_suite_review_decision.md",
            "docs/rc9_v1_go_no_go_current_status.md",
            "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
            "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
            "necessary review input, not sufficient release approval",
        ]:
            assert phrase in text


def test_rc9_v1_go_no_go_review_template_records_non_approvals():
    text = (ROOT / "docs" / "rc9_v1_go_no_go_review_template.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "No TestPyPI upload unless separately approved",
        "No PyPI publication unless separately approved",
        "No tag creation unless separately approved",
        "No GitHub release unless separately approved",
        "No v1.0.0 release unless separately approved",
        "No production-grade validation claim",
        "No formal convergence proof claim",
        "No optical correctness claim",
        "No default optional solver execution",
    ]:
        assert phrase in text
