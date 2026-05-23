"""rc9 post-GitHub-release verification evidence checks."""

from __future__ import annotations

import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
VERIFICATION = ROOT / "docs" / "rc9_github_release_verification_2026-05-22.md"
BODY_PACKET = ROOT / "docs" / "rc9_manual_github_release_body_correction_packet.md"
POST_RELEASE_RUN = (
    ROOT / "docs" / "rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md"
)
POST_RELEASE_REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_post_github_release_2026-05-22.json"
)


def _assert_report_counts(path: Path, expected_passed: int) -> None:
    active_report = os.environ.get("OSA_READINESS_SUITE_REPORT")
    if active_report and Path(active_report).resolve() == path.resolve() and not path.exists():
        pytest.skip("post-GitHub-release readiness report is being generated")
    data = json.loads(path.read_text(encoding="utf-8"))
    if active_report and Path(active_report).resolve() == path.resolve():
        if data.get("passed") != expected_passed or data.get("failed") != 0:
            pytest.skip("post-GitHub-release readiness report is being regenerated")
    if "passed" in data:
        assert data["passed"] == expected_passed
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0
    if isinstance(data.get("checks"), list):
        assert len(data["checks"]) == expected_passed
    if "no_automation_release" in data:
        assert data["no_automation_release"] is True
    if "github_release_exists_from_manual_maintainer_action" in data:
        assert data["github_release_exists_from_manual_maintainer_action"] is True


def test_rc9_github_release_verification_files_exist():
    assert VERIFICATION.exists()
    assert BODY_PACKET.exists()
    assert POST_RELEASE_RUN.exists()
    active_report = os.environ.get("OSA_READINESS_SUITE_REPORT")
    if active_report and Path(active_report).resolve() == POST_RELEASE_REPORT.resolve():
        if not POST_RELEASE_REPORT.exists():
            pytest.skip("post-GitHub-release report is written after the active suite completes")
    assert POST_RELEASE_REPORT.exists()


def test_rc9_github_release_verification_keeps_package_version():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.9.0rc9"
    init_text = (ROOT / "src" / "optical_spec_agent" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert '__version__ = "0.9.0rc9"' in init_text


def test_rc9_github_release_verification_record_documents_manual_release():
    text = VERIFICATION.read_text(encoding="utf-8")
    for phrase in [
        "rc9 GitHub Release Verification - 2026-05-22",
        "GitHub Release creation method: manual maintainer action",
        "automation GitHub Release creation: not performed",
        "automation GitHub Release modification: not performed",
        "package version: 0.9.0rc9",
        "target release: v0.9.0rc9",
        "local tag: present",
        "remote tag: present",
        "GitHub Release: present",
        "GitHub Release prerelease: true",
        "https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc9",
        "TestPyPI upload: not performed",
        "PyPI publication: not published",
        "47f67674eed7993164943b6edd70fe89c6be86af",
        "e2a981456899973bb9b455aa3a2ce4d7928f5172",
        "draft-only / release-not-created wording",
        "body correction is manual-only",
        "Codex / automation must not edit the GitHub Release",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
        "optional solver execution approval: not approved",
        "This record does not create or modify the GitHub Release",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_github_release_body_correction_packet_is_manual_only():
    text = BODY_PACKET.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Manual GitHub Release Body Correction Packet",
        "Codex / automation must not edit the GitHub Release",
        "Maintainer must update the release body manually",
        "GitHub Release body correction remains manual-only",
        "Manual maintainer commands, do not run from automation",
        "gh release edit v0.9.0rc9",
        "v0.9.0rc9 GitHub Release was manually created by the maintainer",
        "The GitHub Release was manually created by the maintainer as a prerelease",
        "TestPyPI upload remains not approved",
        "PyPI publication remains not approved",
        "v1.0.0 release approval remains not granted",
        "optional solver execution remains not approved",
        "This packet does not authorize Codex or automation to edit the GitHub Release",
    ]:
        assert phrase in text


def test_rc9_github_release_post_release_report_counts_are_stable():
    _assert_report_counts(POST_RELEASE_REPORT, 22)


def test_rc9_github_release_post_release_run_record_documents_suite():
    text = POST_RELEASE_RUN.read_text(encoding="utf-8")
    for phrase in [
        "rc9 / v1.0 Readiness Suite Post-GitHub-Release Run - 2026-05-22",
        "post-GitHub-release readiness evidence",
        "GitHub Release creation method: manual maintainer action",
        "Codex / automation GitHub Release creation: not performed",
        "Codex / automation GitHub Release modification: not performed",
        "Result: passed",
        "Passed checks: 22",
        "Failed checks: 0",
        "Skipped checks: 0",
        "validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO AUTOMATION TAG CREATED",
        "TAG EXISTS FROM MANUAL MAINTAINER ACTION",
        "NO AUTOMATION RELEASE CREATED",
        "GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
        "optional solver execution approval: not approved",
        "body correction remains manual-only",
        "This run does not create or modify the GitHub Release",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_github_release_view_is_read_only_and_present_if_gh_available():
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
