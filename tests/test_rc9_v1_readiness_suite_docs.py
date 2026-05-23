"""rc9/v1 readiness suite documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_readiness_suite_docs_exist_and_describe_script():
    for name in ["rc9_v1_readiness_suite.md", "rc9_v1_readiness_suite.zh-CN.md"]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "scripts/run_rc9_v1_readiness_suite.sh",
            "Purpose",
            "What The Script Runs",
            "When To Use It",
            "Options",
            "OSA_READINESS_SUITE_SKIP_BUILD=1",
            "OSA_READINESS_SUITE_SKIP_PYTEST=1",
            "OSA_READINESS_SUITE_REPORT",
            "RC9 V1 READINESS SUITE PASSED",
            "NO SOLVER EXECUTION PERFORMED",
            "NO UPLOAD PERFORMED",
            "NO AUTOMATION TAG CREATED",
            "TAG EXISTS FROM MANUAL MAINTAINER ACTION",
            "NO RELEASE CREATED",
        ]:
            assert phrase in text


def test_rc9_v1_readiness_suite_docs_keep_authorization_boundaries():
    text = (ROOT / "docs" / "rc9_v1_readiness_suite.md").read_text(encoding="utf-8")
    for phrase in [
        "It does not upload TestPyPI or PyPI",
        "It does not create tags",
        "It does not create or modify GitHub releases",
        "It does not execute optional solvers by default",
        "It does not set any optional solver execution approval environment variable",
        "It is not a release authorization",
        "It is not a PyPI authorization",
        "It is not v1.0 approval",
        "docs/rc9_v1_readiness_suite_review_decision.md",
        "docs/rc9_v1_go_no_go_current_status.md",
        "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "docs/rc9_release_draft_approval_verification_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json",
        "validation/rc9_release_approval_status.json",
        "scripts/check_rc9_release_approval_status.py",
        "preflight evidence input only",
        "not sufficient release approval",
        "release draft preparation is approved and recorded",
        "tag was manually created and verified by the maintainer",
        "automation tag creation",
        "The 2026-05-22 no-skip readiness suite run is available as evidence",
        "expected to report 22 checks passed",
        "historical evidence with 21 checks passed",
        "approval-gated 2026-05-22 readiness suite run is available as current",
        "release-draft approval readiness suite run is available as 22-check",
        "post-tag readiness suite run is available as 22-check",
        "post-GitHub-release readiness suite run is available as 22-check",
        "GitHub Release exists from manual maintainer action",
    ]:
        assert phrase in text
