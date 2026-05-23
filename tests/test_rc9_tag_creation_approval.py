"""rc9 manual tag creation approval checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
APPROVAL = ROOT / "docs" / "rc9_tag_creation_approval_2026-05-22.md"
PACKET = ROOT / "docs" / "rc9_manual_tag_creation_packet.md"
VERIFICATION = ROOT / "docs" / "rc9_tag_creation_preflight_verification_2026-05-22.md"
MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
CHECKER = ROOT / "scripts" / "check_rc9_release_approval_status.py"
TAG_APPROVAL_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json"
)
ARCHIVED_REPORT = (
    ROOT / "validation" / "readiness" / "rc9_v1_readiness_suite_2026-05-22.json"
)
APPROVAL_GATED_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json"
)
POST_SWITCH_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_post_version_switch_2026-05-22.json"
)
RELEASE_DRAFT_APPROVAL_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json"
)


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


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_report_counts(path: Path, expected_passed: int) -> None:
    data = _read_json(path)
    if "passed" in data:
        assert data["passed"] == expected_passed
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0
    if isinstance(data.get("checks"), list):
        assert len(data["checks"]) == expected_passed


def _suite_is_generating_report(path: Path) -> bool:
    report_path = os.environ.get("OSA_READINESS_SUITE_REPORT")
    if not report_path:
        return False
    return Path(report_path).resolve() == path.resolve()


def test_rc9_tag_creation_approval_files_exist():
    assert APPROVAL.exists()
    assert PACKET.exists()
    assert VERIFICATION.exists()
    assert MANIFEST.exists()


def test_rc9_tag_creation_approval_keeps_package_version_and_records_manual_tag():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.9.0rc9"
    init_text = (ROOT / "src" / "optical_spec_agent" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert '__version__ = "0.9.0rc9"' in init_text
    if not _local_rc9_tag_available():
        pytest.skip("v0.9.0rc9 tag is not available in this checkout")


def test_rc9_tag_creation_approval_record_bounds_scope():
    text = APPROVAL.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Tag Creation Approval - 2026-05-22",
        "I approve creating tag v0.9.0rc9 for optical-spec-agent.",
        "tag creation approval: granted for manual maintainer action",
        "automation tag creation: not allowed by project policy",
        "package version: 0.9.0rc9",
        "target tag: v0.9.0rc9",
        "v0.9.0rc9 tag: not created by this task",
        "This approval record does not create a tag",
        "This approval record does not push a tag",
        "GitHub release creation: not approved",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "v1.0.0 release approval: not granted",
        "optional solver execution: not approved",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_manual_tag_creation_packet_is_manual_only():
    text = PACKET.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Manual Tag Creation Packet",
        "Codex / automation must not create the tag",
        "Maintainer must execute tag commands manually",
        "GitHub release creation remains",
        "not approved",
        "TestPyPI upload remains not approved",
        "PyPI publication remains",
        "package version: 0.9.0rc9",
        "target tag: v0.9.0rc9",
        "Manual maintainer commands, do not run from automation",
        "git tag -a v0.9.0rc9",
        "git push origin v0.9.0rc9",
        "This packet does not authorize Codex or automation to create or push a tag",
        "does not authorize GitHub release creation",
        "does not authorize TestPyPI upload",
        "does not authorize PyPI publication",
        "does not authorize optional solver execution",
        "does not authorize v1.0.0",
    ]:
        assert phrase in text


def test_rc9_release_approval_manifest_records_manual_tag_status():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert data["schema_version"] == "rc9_release_approval_status.v7"
    assert data["review_status"] == "github_release_manually_created_and_verified"
    approvals = data["approvals"]
    assert approvals["version_switch_to_0_9_0rc9"] == "approved"
    assert approvals["rc9_release_draft"] == "approved"
    assert approvals["tag_creation_v0_9_0rc9"] == "manually_created_and_verified"
    assert approvals["github_release_v0_9_0rc9"] == "manually_created_and_verified"
    assert approvals["testpypi_upload_0_9_0rc9"] == "not_approved"
    assert approvals["pypi_publication"] == "not_approved"
    assert approvals["v1_0_0_release"] == "not_granted"
    assert approvals["optional_solver_execution"] == "not_approved"
    assert data["safety_boundaries"]["tag_created_by_maintainer"] is True
    assert data["safety_boundaries"]["automation_tag_creation_disallowed"] is True
    assert data["safety_boundaries"]["github_release_creation_approved_for_manual_action"] is True
    assert data["safety_boundaries"]["automation_github_release_creation_disallowed"] is True
    assert data["safety_boundaries"]["github_release_created_by_maintainer"] is True
    assert data["safety_boundaries"]["no_github_release_created_by_automation"] is True
    assert data["safety_boundaries"]["no_github_release_modified_by_automation"] is True
    assert (
        data["operation_records"]["tag_creation_v0_9_0rc9"]
        == "docs/rc9_tag_creation_verification_2026-05-22.md"
    )


def test_rc9_release_approval_checker_passes_after_manual_tag_approval():
    if not _local_rc9_tag_available():
        pytest.skip("v0.9.0rc9 tag is not available in this checkout")
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--json"],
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
    assert summary["tag_manually_created_and_verified"] is True
    assert summary["github_release_approved_for_manual_creation"] is True
    assert summary["github_release_manually_created_and_verified"] is True
    assert summary["github_release_created"] is True
    assert summary["local_tag_present"] is True
    assert summary["automation_tag_creation_allowed"] is False
    assert summary["no_github_release_created_by_automation"] is True
    assert summary["no_github_release_modified_by_automation"] is True
    assert summary["no_upload_performed"] is True


def test_rc9_tag_creation_preflight_verification_records_final_checks():
    text = VERIFICATION.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Tag Creation Preflight Verification - 2026-05-22",
        "not automation tag creation",
        "Package version: 0.9.0rc9",
        "Target tag: v0.9.0rc9",
        "validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json",
        "v0.9.0rc9 tag: not created by this task",
        "tag-approval readiness suite: 22 passed / 0 failed / 0 skipped",
        "optical_spec_agent-0.9.0rc9-py3-none-any.whl",
        "optical_spec_agent-0.9.0rc9.tar.gz",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "automation tag creation: not approved",
        "GitHub release approval: not approved",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
        "does not authorize Codex or automation to create or push a tag",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_tag_creation_readiness_reports_are_stable():
    if not _suite_is_generating_report(TAG_APPROVAL_REPORT):
        assert TAG_APPROVAL_REPORT.exists()
        _assert_report_counts(TAG_APPROVAL_REPORT, 22)
    _assert_report_counts(ARCHIVED_REPORT, 21)
    _assert_report_counts(APPROVAL_GATED_REPORT, 22)
    _assert_report_counts(POST_SWITCH_REPORT, 22)
    _assert_report_counts(RELEASE_DRAFT_APPROVAL_REPORT, 22)
