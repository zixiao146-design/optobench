"""rc9 release draft approval review checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_release_draft_approval_review_files_exist():
    for path in [
        ROOT / "docs" / "rc9_release_draft_approval_review.md",
        ROOT / "docs" / "rc9_release_draft_approval_2026-05-22.md",
        ROOT / "docs" / "rc9_release_draft_approval_verification_2026-05-22.md",
        ROOT / "docs" / "rc9_tag_creation_approval_2026-05-22.md",
        ROOT / "docs" / "rc9_manual_tag_creation_packet.md",
        ROOT / "docs" / "rc9_version_switch_preflight_checklist.md",
        ROOT / "docs" / "rc9_release_approval_status_manifest.md",
        ROOT / "validation" / "rc9_release_approval_status.json",
        ROOT / "scripts" / "check_rc9_release_approval_status.py",
        ROOT
        / "docs"
        / "rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        ROOT
        / "validation"
        / "readiness"
        / "rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
    ]:
        assert path.exists()


def test_rc9_release_draft_approval_review_records_draft_approval_boundaries():
    text = (ROOT / "docs" / "rc9_release_draft_approval_review.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "rc9 Release Draft Approval Review",
        "review status: release draft approval granted",
        "rc9 release draft approval: granted",
        "version switch approval: granted and performed",
        "v0.9.0rc9 tag creation: approved for manual maintainer action only",
        "automation tag creation: not allowed by project policy",
        "GitHub Release creation: approved for manual maintainer action only",
        "automation GitHub Release creation: not allowed by project policy",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "v1.0.0 release approval: not granted",
        "readiness suite: 21 passed / 0 failed / 0 skipped",
        "approval-gated readiness suite: 22 passed / 0 failed / 0 skipped",
        "release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped",
        "full pytest: 1009 passed / 4 warnings",
        "make check: passed, docs consistency ready",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent",
        "I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9",
        "I approve creating tag v0.9.0rc9 for optical-spec-agent",
        "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent",
        "I approve TestPyPI upload for optical-spec-agent version 0.9.0rc9",
        "Release draft preparation approval is granted",
        "Version switch approval is recorded separately",
        "Tag creation approval is granted for manual maintainer action only",
        "GitHub Release creation is approved for manual maintainer action only",
        "No automation tag creation is approved by this review",
        "No automation GitHub Release creation is approved by this review",
        "No TestPyPI upload is approved by this review",
        "No PyPI publication is approved by this review",
        "No v1.0.0 release is approved by this review",
        "machine-checkable approval status manifest",
        "approved rc9 release draft preparation",
        "manual GitHub Release approval",
    ]:
        assert phrase in text


def test_rc9_version_switch_preflight_checklist_is_future_only():
    text = (
        ROOT / "docs" / "rc9_version_switch_preflight_checklist.md"
    ).read_text(encoding="utf-8")

    for phrase in [
        "rc9 Version Switch Preflight Checklist",
        "prepared before the version switch",
        "current package version is 0.9.0rc9",
        "pyproject.toml project.version from 0.9.0rc9.dev0 to 0.9.0rc9",
        "__version__ from 0.9.0rc9.dev0 to 0.9.0rc9",
        "Version switch approval has now been recorded separately",
        "This checklist does not approve tag creation",
        "This checklist does not approve GitHub release creation",
        "This checklist does not approve TestPyPI upload",
        "This checklist does not approve PyPI publication",
        "This checklist does not approve v1.0.0",
        "This checklist does not approve optional solver execution",
        "check_rc9_release_approval_status.py --json",
        "approval-gated readiness suite JSON report reviewed",
        "future approved version-switch task only",
    ]:
        assert phrase in text
