"""rc9/v1 readiness suite run evidence record checks."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_DOC = ROOT / "docs" / "rc9_v1_readiness_suite_run_2026-05-22.md"
RUN_JSON = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_2026-05-22.json"
)


def test_rc9_v1_readiness_suite_run_record_exists_and_keeps_boundaries():
    assert RUN_DOC.exists()
    assert RUN_JSON.exists()
    text = RUN_DOC.read_text(encoding="utf-8")

    for phrase in [
        "rc9 / v1.0 Readiness Suite Run - 2026-05-22",
        "readiness evidence record",
        "Result: passed",
        "Passed checks: 21",
        "Failed checks: 0",
        "Skipped checks: 0",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "rc9 release draft approval: not granted",
        "TestPyPI upload approval: not granted",
        "PyPI publication approval: not granted",
        "tag creation approval: not granted",
        "GitHub release approval: not granted",
        "version switch to 0.9.0rc9: not approved",
        "version switch to 1.0.0: not approved",
        "v1.0.0 release approval: not granted",
        "necessary review input, not sufficient release approval",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_decision_packet.md",
        "Draft materials do not authorize version switch",
    ]:
        assert phrase in text


def test_rc9_v1_readiness_suite_json_report_is_valid_and_safe():
    data = json.loads(RUN_JSON.read_text(encoding="utf-8"))

    if "passed" in data:
        assert data["passed"] == 21
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0

    for key in ["no_upload", "no_tag", "no_release"]:
        if key in data:
            assert data[key] is True
    if "no_solver_execution_by_default" in data:
        assert data["no_solver_execution_by_default"] is True

    checks = data.get("checks")
    if checks is not None:
        assert isinstance(checks, list)
        assert len(checks) == 21
        assert all(check.get("status") in {"passed", "skipped"} for check in checks)


def test_archived_run_remains_historical_21_check_evidence():
    data = json.loads(RUN_JSON.read_text(encoding="utf-8"))
    assert data.get("passed") == 21
    assert data.get("failed") == 0
    assert data.get("skipped") == 0
    checks = data.get("checks")
    assert isinstance(checks, list)
    assert len(checks) == 21
