"""rc9/v1 current go/no-go status checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_go_no_go_current_status_exists_and_lists_decisions():
    path = ROOT / "docs" / "rc9_v1_go_no_go_current_status.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "rc9 / v1.0 Go / No-go Current Status",
        "Prepare v0.9.0rc9 release draft",
        "Upload TestPyPI",
        "Publish PyPI",
        "Create v0.9.0rc9 tag",
        "Create GitHub release",
        "Switch version to 1.0.0",
        "Create v1.0.0 release",
        "Run optional solvers",
        "Continue backend readiness engineering",
        "Use rc9 release draft packet",
        "Review rc9 release-draft approval",
        "Use rc9 version-switch approval",
        "Check rc9 release approval status manifest",
        "Use manual tag creation packet",
        "Use manual GitHub Release creation packet",
        "Correct GitHub release body",
        "Record approval-gated readiness suite evidence",
        "readiness suite pass does not equal release approval",
        "The 2026-05-22 no-skip readiness suite run is available as evidence",
        "A passing run is necessary review input, not sufficient release approval",
        "separate explicit maintainer approval",
    ]:
        assert phrase in text


def test_rc9_v1_go_no_go_current_status_keeps_conservative_boundaries():
    text = (ROOT / "docs" / "rc9_v1_go_no_go_current_status.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "No / not approved",
        "Optional future / not current blocker",
        "Yes / draft preparation approved",
        "Exact approval phrase is recorded",
        "The rc9 release-draft approval is recorded for release draft preparation only",
        "Tag creation approval is now recorded for manual maintainer action only",
        "GitHub Release creation approval is recorded for manual maintainer action",
        "tag was manually created and verified by the maintainer",
        "GitHub Release was manually created and verified",
        "docs/rc9_github_release_creation_approval_2026-05-22.md",
        "docs/rc9_manual_github_release_creation_packet.md",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "automation tag creation remains prohibited",
        "automation GitHub Release creation/modification remains prohibited",
        "The version-switch approval is recorded and performed",
        "release approval status manifest and checker",
        "quality/readiness evidence chain",
        "approval-gated 2026-05-22 readiness suite run is available as current",
        "historical archived 2026-05-22 run remains 21-check evidence",
        "No automation tag creation, automation GitHub Release creation/modification",
        "Codex / automation must not create or modify the GitHub Release",
        "release-draft approval readiness suite run is available as 22-check",
        "current safe next action is backend readiness engineering and evidence review",
        "No production-grade physical validation claim is made",
        "No production-grade solver validation claim is made",
        "No formal convergence proof claim is made",
        "No optical correctness claim is made",
    ]:
        assert phrase in text
