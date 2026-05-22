"""Approval-gated rc9/v1 readiness suite evidence record checks."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_DOC = (
    ROOT
    / "docs"
    / "rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md"
)
RUN_JSON = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json"
)
HISTORICAL_JSON = (
    ROOT
    / "validation"
    / "readiness"
    / "rc9_v1_readiness_suite_2026-05-22.json"
)


def test_approval_gated_readiness_suite_run_record_exists_and_keeps_boundaries():
    assert RUN_DOC.exists()
    assert RUN_JSON.exists()
    text = RUN_DOC.read_text(encoding="utf-8")

    for phrase in [
        "rc9 / v1.0 Readiness Suite With Approval Gate Run - 2026-05-22",
        "includes the rc9 release approval status gate",
        "current 22-check evidence",
        "historical 21-check evidence",
        "Result: passed",
        "Passed checks: 22",
        "Failed checks: 0",
        "Skipped checks: 0",
        "approval status gate: passed",
        "review status: pending maintainer approval",
        "all approvals remain not_granted / not_approved",
        "version remains 0.9.0rc9.dev0",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "rc9 release draft approval: not granted",
        "version switch to 0.9.0rc9: not approved",
        "tag creation approval: not approved",
        "GitHub release approval: not approved",
        "TestPyPI upload approval: not approved",
        "PyPI publication approval: not approved",
        "v1.0.0 release approval: not granted",
        "optional solver execution approval: not approved",
        "necessary review input, not sufficient release approval",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_approval_gated_readiness_suite_json_report_is_valid_and_safe():
    data = json.loads(RUN_JSON.read_text(encoding="utf-8"))

    if "passed" in data:
        assert data["passed"] == 22
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0

    checks = data.get("checks")
    if checks is not None:
        assert isinstance(checks, list)
        assert len(checks) == 22
        joined = "\n".join(
            f"{check.get('name', '')} {check.get('command', '')}" for check in checks
        )
        assert (
            "rc9 release approval status" in joined
            or "check_rc9_release_approval_status.py" in joined
        )

    for key in ["no_upload", "no_tag", "no_release"]:
        if key in data:
            assert data[key] is True
    if "no_solver_execution_by_default" in data:
        assert data["no_solver_execution_by_default"] is True


def test_historical_readiness_suite_json_remains_21_check_evidence():
    data = json.loads(HISTORICAL_JSON.read_text(encoding="utf-8"))

    if "passed" in data:
        assert data["passed"] == 21
    if "failed" in data:
        assert data["failed"] == 0
    if "skipped" in data:
        assert data["skipped"] == 0

    checks = data.get("checks")
    if checks is not None:
        assert isinstance(checks, list)
        assert len(checks) == 21
