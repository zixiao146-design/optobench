"""rc9 manual GitHub Release creation approval checks."""

from __future__ import annotations

import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
APPROVAL = ROOT / "docs" / "rc9_github_release_creation_approval_2026-05-22.md"
PACKET = ROOT / "docs" / "rc9_manual_github_release_creation_packet.md"
VERIFICATION = ROOT / "docs" / "rc9_github_release_preflight_verification_2026-05-22.md"
MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
PRE_RELEASE_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_github_release_approval_2026-05-22.json"
)
POST_TAG_REPORT = (
    ROOT / "validation" / "readiness" / "rc9_v1_readiness_suite_post_tag_2026-05-22.json"
)


def _assert_report_counts(path: Path, expected_passed: int) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    active_report = os.environ.get("OSA_READINESS_SUITE_REPORT")
    if active_report and Path(active_report).resolve() == path.resolve():
        if data.get("passed") != expected_passed or data.get("failed") != 0:
            pytest.skip("GitHub-release approval readiness report is being regenerated")
    if "passed" in data:
        assert data["passed"] == expected_passed
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0
    if isinstance(data.get("checks"), list):
        assert len(data["checks"]) == expected_passed


def test_rc9_github_release_creation_approval_files_exist():
    assert APPROVAL.exists()
    assert PACKET.exists()
    assert VERIFICATION.exists()
    active_report = os.environ.get("OSA_READINESS_SUITE_REPORT")
    if active_report and Path(active_report).resolve() == PRE_RELEASE_REPORT.resolve():
        if not PRE_RELEASE_REPORT.exists():
            pytest.skip("GitHub-release approval report is written after the active suite completes")
    assert PRE_RELEASE_REPORT.exists()


def test_rc9_github_release_creation_approval_keeps_package_version():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.9.0rc9"
    init_text = (ROOT / "src" / "optical_spec_agent" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert '__version__ = "0.9.0rc9"' in init_text


def test_rc9_github_release_creation_approval_record_bounds_scope():
    text = APPROVAL.read_text(encoding="utf-8")
    for phrase in [
        "rc9 GitHub Release Creation Approval - 2026-05-22",
        "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent.",
        "GitHub release creation approval: granted for manual maintainer action",
        "automation GitHub release creation: not allowed by project policy",
        "package version: 0.9.0rc9",
        "target release: v0.9.0rc9",
        "GitHub release: not created by this task",
        "This approval record does not create a GitHub Release",
        "This approval record does not run any release creation command",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "v1.0.0 release approval: not granted",
        "optional solver execution: not approved",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_manual_github_release_packet_is_manual_only():
    text = PACKET.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Manual GitHub Release Creation Packet",
        "Codex / automation must not create the GitHub Release",
        "Maintainer must execute release creation manually",
        "GitHub Release creation is approved for manual maintainer action only",
        "TestPyPI upload remains not approved",
        "PyPI publication remains not approved",
        "package version: 0.9.0rc9",
        "target release: v0.9.0rc9",
        "target tag: v0.9.0rc9",
        "Manual maintainer commands, do not run from automation",
        "gh release create v0.9.0rc9",
        "This packet does not authorize Codex or automation to create a GitHub Release",
        "does not authorize TestPyPI upload",
        "does not authorize PyPI publication",
        "does not authorize optional solver execution",
        "does not authorize v1.0.0",
    ]:
        assert phrase in text


def test_rc9_github_release_preflight_verification_records_final_checks():
    text = VERIFICATION.read_text(encoding="utf-8")
    for phrase in [
        "rc9 GitHub Release Preflight Verification - 2026-05-22",
        "pre-GitHub-release verification evidence",
        "Package version: 0.9.0rc9",
        "Target tag: v0.9.0rc9",
        "GitHub release: not created",
        "gh release view v0.9.0rc9`: release not found",
        "GitHub-release approval readiness suite: 22 passed / 0 failed / 0 skipped",
        "optical_spec_agent-0.9.0rc9-py3-none-any.whl",
        "optical_spec_agent-0.9.0rc9.tar.gz",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO RELEASE CREATED",
        "NO AUTOMATION GITHUB RELEASE CREATED",
        "TAG EXISTS FROM MANUAL MAINTAINER ACTION",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_github_release_approval_manifest_records_manual_release_status():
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
    assert data["operation_records"]["github_release_v0_9_0rc9"] == (
        "docs/rc9_github_release_verification_2026-05-22.md"
    )
    assert data["manual_operation_packets"]["github_release_body_correction"] == (
        "docs/rc9_manual_github_release_body_correction_packet.md"
    )
    assert data["github_release_verification"]["github_release_present"] is True
    assert data["github_release_verification"]["github_release_created_by_maintainer"] is True
    assert data["github_release_verification"]["github_release_created_by_automation"] is False
    assert data["github_release_verification"]["github_release_modified_by_automation"] is False
    assert data["github_release_verification"]["body_correction_needed"] is True


def test_rc9_github_release_approval_readiness_reports_are_stable():
    _assert_report_counts(POST_TAG_REPORT, 22)
    if not (
        os.environ.get("OSA_READINESS_SUITE_REPORT")
        and Path(os.environ["OSA_READINESS_SUITE_REPORT"]).resolve() == PRE_RELEASE_REPORT.resolve()
    ):
        assert PRE_RELEASE_REPORT.exists()
        _assert_report_counts(PRE_RELEASE_REPORT, 22)


def test_rc9_github_release_is_present_if_gh_is_available():
    result = subprocess.run(
        ["gh", "release", "view", "v0.9.0rc9", "--json", "tagName,isPrerelease,url"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=False,
    )
    if result.returncode == 127:
        pytest.skip("gh is not available in this environment")
    if result.returncode == 4 and "GH_TOKEN" in result.stderr:
        pytest.skip("gh is available but not authenticated in this environment")
    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["tagName"] == "v0.9.0rc9"
    assert payload["isPrerelease"] is True
    assert payload["url"].endswith("/releases/tag/v0.9.0rc9")
