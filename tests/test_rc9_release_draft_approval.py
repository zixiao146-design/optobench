"""rc9 release draft approval and verification checks."""

from __future__ import annotations

import json
import os
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APPROVAL = ROOT / "docs" / "rc9_release_draft_approval_2026-05-22.md"
VERIFICATION = ROOT / "docs" / "rc9_release_draft_approval_verification_2026-05-22.md"
REPORT = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json"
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


def test_rc9_release_draft_approval_files_exist():
    assert APPROVAL.exists()
    assert VERIFICATION.exists()
    assert REPORT.exists()


def test_rc9_release_draft_approval_keeps_package_version():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.9.0rc9"
    init_text = (ROOT / "src" / "optical_spec_agent" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert '__version__ = "0.9.0rc9"' in init_text


def test_rc9_release_draft_approval_record_bounds_release_actions():
    text = APPROVAL.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Release Draft Approval - 2026-05-22",
        "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent.",
        "rc9 release draft approval: granted",
        "approval scope: release draft preparation only",
        "package version: 0.9.0rc9",
        "v0.9.0rc9 tag: not created",
        "GitHub release: not created",
        "TestPyPI upload: not performed",
        "PyPI publication: not published",
        "v0.9.0rc9 tag creation: not approved",
        "GitHub release creation: not approved",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "v1.0.0 release approval: not granted",
    ]:
        assert phrase in text


def test_rc9_release_draft_approval_verification_records_evidence():
    text = VERIFICATION.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Release Draft Approval Verification - 2026-05-22",
        "Package version: 0.9.0rc9",
        "pyproject.toml version: 0.9.0rc9",
        "__version__: 0.9.0rc9",
        "v0.9.0rc9 tag: not created",
        "GitHub release: not created",
        "TestPyPI upload: not performed",
        "PyPI publication: not published",
        "release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped",
        "optical_spec_agent-0.9.0rc9-py3-none-any.whl",
        "optical_spec_agent-0.9.0rc9.tar.gz",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "tag creation approval: not approved",
        "GitHub release approval: not approved",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
    ]:
        assert phrase in text


def test_rc9_release_draft_approval_readiness_reports_are_stable():
    if not _suite_is_generating_report(REPORT):
        _assert_report_counts(REPORT, 22)
    _assert_report_counts(ARCHIVED_REPORT, 21)
    _assert_report_counts(APPROVAL_GATED_REPORT, 22)
    _assert_report_counts(POST_SWITCH_REPORT, 22)
