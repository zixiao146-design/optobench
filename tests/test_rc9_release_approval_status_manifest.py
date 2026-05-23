"""rc9 release approval status manifest checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
CHECKER = ROOT / "scripts" / "check_rc9_release_approval_status.py"
DOC = ROOT / "docs" / "rc9_release_approval_status_manifest.md"


def _local_rc9_tag_available() -> bool:
    result = subprocess.run(
        ["git", "tag", "--list", "v0.9.0rc9"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip() == "v0.9.0rc9"


def _github_release_view_available() -> bool:
    result = subprocess.run(
        ["gh", "release", "view", "v0.9.0rc9", "--json", "tagName"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=False,
    )
    if result.returncode == 127:
        return False
    if result.returncode == 4 and "GH_TOKEN" in result.stderr:
        return False
    return result.returncode == 0


def test_rc9_release_approval_status_files_exist():
    assert MANIFEST.exists()
    assert CHECKER.exists()
    assert DOC.exists()


def test_rc9_release_approval_status_manifest_records_manual_github_release_verification():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert data["schema_version"] == "rc9_release_approval_status.v7"
    assert data["package_version"] == "0.9.0rc9"
    assert data["review_status"] == "github_release_manually_created_and_verified"

    approvals = data["approvals"]
    assert approvals["rc9_release_draft"] == "approved"
    assert approvals["version_switch_to_0_9_0rc9"] == "approved"
    assert approvals["tag_creation_v0_9_0rc9"] == "manually_created_and_verified"
    assert approvals["github_release_v0_9_0rc9"] == "manually_created_and_verified"
    assert approvals["testpypi_upload_0_9_0rc9"] == "not_approved"
    assert approvals["pypi_publication"] == "not_approved"
    assert approvals["v1_0_0_release"] == "not_granted"
    assert approvals["optional_solver_execution"] == "not_approved"
    assert sorted(key for key, value in approvals.items() if value == "approved") == [
        "rc9_release_draft",
        "version_switch_to_0_9_0rc9",
    ]
    assert "approved" not in {
        approvals["testpypi_upload_0_9_0rc9"],
        approvals["pypi_publication"],
        approvals["v1_0_0_release"],
        approvals["optional_solver_execution"],
    }
    assert (
        data["approval_records"]["rc9_release_draft"]
        == "docs/rc9_release_draft_approval_2026-05-22.md"
    )
    assert (
        data["approval_records"]["version_switch_to_0_9_0rc9"]
        == "docs/rc9_version_switch_approval_2026-05-22.md"
    )
    assert (
        data["approval_records"]["tag_creation_v0_9_0rc9"]
        == "docs/rc9_tag_creation_approval_2026-05-22.md"
    )
    assert (
        data["approval_records"]["github_release_v0_9_0rc9"]
        == "docs/rc9_github_release_creation_approval_2026-05-22.md"
    )
    assert (
        data["operation_records"]["tag_creation_v0_9_0rc9"]
        == "docs/rc9_tag_creation_verification_2026-05-22.md"
    )
    assert (
        data["operation_records"]["github_release_v0_9_0rc9"]
        == "docs/rc9_github_release_verification_2026-05-22.md"
    )
    assert (
        data["manual_operation_packets"]["github_release_v0_9_0rc9"]
        == "docs/rc9_manual_github_release_creation_packet.md"
    )
    assert (
        data["manual_operation_packets"]["github_release_body_correction"]
        == "docs/rc9_manual_github_release_body_correction_packet.md"
    )
    assert (
        data["evidence"]["post_github_release_readiness_suite_run"]
        == "docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md"
    )
    safety = data["safety_boundaries"]
    assert safety["tag_created_by_maintainer"] is True
    assert safety["automation_tag_creation_disallowed"] is True
    assert safety["github_release_created_by_maintainer"] is True
    assert safety["no_github_release_created_by_automation"] is True
    assert safety["no_github_release_modified_by_automation"] is True
    assert safety["github_release_body_correction_manual_only"] is True
    assert all(safety.values())
    assert data["tag_verification"]["local_tag_present"] is True
    assert data["tag_verification"]["remote_tag_present"] is True
    release = data["github_release_verification"]
    assert release["github_release_present"] is True
    assert release["github_release_created_by_maintainer"] is True
    assert release["github_release_created_by_automation"] is False
    assert release["github_release_modified_by_automation"] is False
    assert release["github_release_prerelease"] is True
    assert release["body_correction_needed"] is True


def test_rc9_release_approval_status_checker_passes_with_json_output():
    if not _local_rc9_tag_available():
        pytest.skip("v0.9.0rc9 tag is not available in this checkout")
    if not _github_release_view_available():
        pytest.skip("GitHub Release view is not available in this environment")
    result = subprocess.run(
        [
            sys.executable,
            str(CHECKER),
            "--json",
            "--require-remote-tag",
            "--require-github-release-present",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    summary = json.loads(result.stdout)
    assert summary["status"] == "passed"
    assert summary["schema_version"] == "rc9_release_approval_status.v7"
    assert summary["package_version"] == "0.9.0rc9"
    assert summary["version_switch_approved"] is True
    assert summary["version_switch_performed"] is True
    assert summary["rc9_release_draft_approved"] is True
    assert summary["tag_manually_created_and_verified"] is True
    assert summary["github_release_manually_created_and_verified"] is True
    assert summary["github_release_created_by_maintainer"] is True
    assert summary["github_release_created_by_automation"] is False
    assert summary["github_release_present"] is True
    assert summary["github_release_prerelease"] is True
    assert summary["local_tag_present"] is True
    assert summary["remote_tag_present"] is True
    assert summary["automation_tag_creation_allowed"] is False
    assert summary["automation_github_release_creation_allowed"] is False
    assert summary["no_github_release_created_by_automation"] is True
    assert summary["no_github_release_modified_by_automation"] is True
    assert summary["no_upload_performed"] is True


def test_rc9_release_approval_status_doc_keeps_non_approval_boundaries():
    text = DOC.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Release Approval Status Manifest",
        "machine-checkable approval gate",
        "schema version is `rc9_release_approval_status.v7`",
        "`tag_creation_v0_9_0rc9` is `manually_created_and_verified`",
        "`github_release_v0_9_0rc9` is `manually_created_and_verified`",
        "local `v0.9.0rc9` tag exists",
        "remote `v0.9.0rc9` tag can be required",
        "GitHub Release presence can be required",
        "This manifest records approved rc9 release draft preparation",
        "This manifest records that the `v0.9.0rc9` tag was manually created and verified",
        "This manifest records that the `v0.9.0rc9` GitHub Release was manually created",
        "This manifest records that GitHub Release body correction is manual-only",
        "This manifest does not approve automation tag creation",
        "This manifest does not approve automation GitHub Release creation",
        "This manifest does not approve automation GitHub Release modification",
        "This manifest does not approve TestPyPI upload",
        "This manifest does not approve PyPI publication",
        "This manifest does not approve v1.0.0",
        "future maintainer approval",
        "explicit approval phrase",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "docs/rc9_github_release_creation_approval_2026-05-22.md",
        "docs/rc9_manual_github_release_creation_packet.md",
        "docs/rc9_github_release_preflight_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "docs/rc9_version_switch_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_verification_2026-05-22.md",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json",
        "historical archived 2026-05-22 run remains 21-check evidence",
    ]:
        assert phrase in text
