"""rc9 version switch approval and post-switch evidence checks."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APPROVAL = ROOT / "docs" / "rc9_version_switch_approval_2026-05-22.md"
VERIFICATION = ROOT / "docs" / "rc9_version_switch_verification_2026-05-22.md"
POST_SWITCH_REPORT = (
    ROOT / "validation" / "readiness" / "rc9_v1_readiness_suite_post_version_switch_2026-05-22.json"
)
ARCHIVED_REPORT = ROOT / "validation" / "readiness" / "rc9_v1_readiness_suite_2026-05-22.json"
APPROVAL_GATED_REPORT = (
    ROOT / "validation" / "readiness" / "rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json"
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _assert_report_counts(path: Path, *, passed: int, failed: int, skipped: int) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "passed" in data:
        assert data["passed"] == passed
    if "failed" in data:
        assert data["failed"] == failed
    if "skipped" in data:
        assert data["skipped"] == skipped
    if "checks" in data:
        assert len(data["checks"]) == passed + failed + skipped


def test_rc9_version_switch_files_exist():
    assert APPROVAL.exists()
    assert VERIFICATION.exists()
    assert POST_SWITCH_REPORT.exists()


def test_package_version_is_switched_to_rc9():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.9.0rc9"
    init_text = _read(ROOT / "src" / "optical_spec_agent" / "__init__.py")
    assert '__version__ = "0.9.0rc9"' in init_text


def test_rc9_version_switch_approval_record_bounds_release_actions():
    text = _read(APPROVAL)
    for phrase in [
        "rc9 Version Switch Approval - 2026-05-22",
        "I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9.",
        "version switch approval: granted",
        "approved target version: 0.9.0rc9",
        "rc9 release draft approval: not granted",
        "v0.9.0rc9 tag creation: not approved",
        "GitHub release creation: not approved",
        "TestPyPI upload: not approved",
        "PyPI publication: not approved",
        "v1.0.0 release approval: not granted",
    ]:
        assert phrase in text


def test_rc9_version_switch_verification_record_bounds_release_actions():
    text = _read(VERIFICATION)
    for phrase in [
        "rc9 Version Switch Verification - 2026-05-22",
        "Source version: 0.9.0rc9.dev0",
        "Target version: 0.9.0rc9",
        "pyproject.toml version: 0.9.0rc9",
        "__version__: 0.9.0rc9",
        "approval-gated readiness suite: 22 passed / 0 failed / 0 skipped",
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


def test_post_switch_readiness_report_and_historical_reports_are_preserved():
    _assert_report_counts(POST_SWITCH_REPORT, passed=22, failed=0, skipped=0)
    _assert_report_counts(ARCHIVED_REPORT, passed=21, failed=0, skipped=0)
    _assert_report_counts(APPROVAL_GATED_REPORT, passed=22, failed=0, skipped=0)
