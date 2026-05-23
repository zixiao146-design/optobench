"""rc9 release draft packet checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_release_draft_packet_files_exist():
    for path in [
        ROOT / "docs" / "release_notes_v0.9.0rc9.md",
        ROOT / "docs" / "github_release_draft_v0.9.0rc9.md",
        ROOT / "docs" / "rc9_release_draft_decision_packet.md",
        ROOT / "docs" / "rc9_release_draft_approval_review.md",
        ROOT / "docs" / "rc9_release_draft_approval_2026-05-22.md",
        ROOT / "docs" / "rc9_release_draft_approval_verification_2026-05-22.md",
        ROOT / "docs" / "rc9_tag_creation_approval_2026-05-22.md",
        ROOT / "docs" / "rc9_manual_tag_creation_packet.md",
        ROOT / "docs" / "rc9_version_switch_preflight_checklist.md",
        ROOT / "docs" / "rc9_release_approval_status_manifest.md",
        ROOT / "validation" / "rc9_release_approval_status.json",
        ROOT
        / "docs"
        / "rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        ROOT
        / "validation"
        / "readiness"
        / "rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
    ]:
        assert path.exists()


def test_rc9_release_notes_draft_keeps_non_approval_boundaries():
    text = (ROOT / "docs" / "release_notes_v0.9.0rc9.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "v0.9.0rc9 Release Notes Draft",
        "release notes draft",
        "v0.9.0rc9 release draft approval: granted",
        "v0.9.0rc9 tag: manually created and verified by maintainer",
        "v0.9.0rc9 tag creation approval: granted for manual maintainer action only",
        "automation tag creation: not allowed by project policy",
        "GitHub release: manually created and verified by maintainer as prerelease",
        "GitHub release body correction: manual-only packet prepared",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed",
        "Full readiness suite: 21 passed / 0 failed / 0 skipped",
        "Release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO AUTOMATION RELEASE CREATED",
        "GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION",
        "Local build verified these v0.9.0rc9 dist artifact names",
        "No production-grade physical validation",
        "No formal convergence proof",
        "No optical correctness claim",
    ]:
        assert phrase in text


def test_rc9_github_release_draft_is_draft_text_only():
    text = (ROOT / "docs" / "github_release_draft_v0.9.0rc9.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "optical-spec-agent v0.9.0rc9 Release Draft",
        "English Summary",
        "中文简介",
        "21 passed / 0 failed / 0 skipped",
        "v0.9.0rc9 tag creation approval is recorded for manual maintainer action",
        "This task history does not create a tag",
        "push a tag",
        "Version is now 0.9.0rc9",
    ]:
        assert phrase in text


def test_rc9_release_draft_decision_packet_requires_future_approvals():
    text = (ROOT / "docs" / "rc9_release_draft_decision_packet.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "rc9 Release Draft Decision Packet",
        "maintainer review packet",
        "current package version: 0.9.0rc9",
        "v0.9.0rc9 tag: manually created and verified by maintainer",
        "Draft Materials Prepared",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_approval_review.md",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "docs/rc9_github_release_creation_approval_2026-05-22.md",
        "docs/rc9_manual_github_release_creation_packet.md",
        "docs/rc9_github_release_preflight_verification_2026-05-22.md",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "docs/rc9_version_switch_preflight_checklist.md",
        "validation/rc9_release_approval_status.json",
        "docs/rc9_release_approval_status_manifest.md",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "docs/rc9_version_switch_approval_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json",
        "Approval-gated readiness suite: 22 passed / 0 failed / 0 skipped",
        "rc9 release draft preparation: approved",
        "The version-switch approval is recorded separately",
        "machine-checkable release-draft",
        "Release draft preparation approval is granted",
        "Version switch is approved and performed",
        "Tag creation is approved for manual maintainer action only",
        "GitHub Release creation is approved for manual maintainer action only",
        "No automation tag creation is approved",
        "No automation GitHub Release creation or modification is approved",
        "No TestPyPI upload is approved",
        "No PyPI publication is approved",
        "No v1.0.0 release is approved",
        "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent",
        "I approve creating tag v0.9.0rc9 for optical-spec-agent",
        "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent",
        "I approve TestPyPI upload for optical-spec-agent version 0.9.0rc9",
    ]:
        assert phrase in text
