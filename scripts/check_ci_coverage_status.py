#!/usr/bin/env python3
"""Check rc9 CI coverage status without network, upload, tags, or solvers."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STATUS_PATH = ROOT / "validation" / "ci_coverage_status.json"


def _load_status(path: Path = STATUS_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_workflow_audit() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from audit_ci_workflows import build_report  # type: ignore
    finally:
        try:
            sys.path.remove(str(ROOT / "scripts"))
        except ValueError:
            pass
    return build_report()


def build_report() -> dict[str, Any]:
    status = _load_status()
    workflow_audit = _load_workflow_audit()
    errors: list[str] = []

    if status.get("schema_version") != "ci_coverage_status.v0.1":
        errors.append("unexpected ci coverage status schema_version")
    if status.get("current_public_prerelease") != "v0.9.0rc8":
        errors.append("current_public_prerelease must remain v0.9.0rc8")
    if status.get("main_development_version") != "0.9.0rc9.dev0":
        errors.append("main_development_version must remain 0.9.0rc9.dev0")

    automatic_ci = status.get("automatic_ci", {})
    automatic_os = set(automatic_ci.get("os", []))
    automatic_python = set(automatic_ci.get("python_versions", []))
    if "ubuntu-latest" not in automatic_os:
        errors.append("automatic CI must include ubuntu-latest")
    if "3.11" not in automatic_python:
        errors.append("automatic CI must include Python 3.11")

    workflow_platforms = set(workflow_audit.get("platform_coverage", []))
    workflow_versions = set(workflow_audit.get("python_versions", []))
    if "ubuntu-latest" not in workflow_platforms:
        errors.append("workflow audit did not find ubuntu-latest")
    if "3.11" not in workflow_versions:
        errors.append("workflow audit did not find Python 3.11")
    if workflow_audit.get("status") != "passed":
        errors.append("CI workflow audit must pass")

    deferred = status.get("deferred", {})
    windows = str(deferred.get("windows", "")).lower()
    optional_solver_ci = str(deferred.get("optional_solver_ci", "")).lower()
    pypi = str(deferred.get("pyPI_publication", "")).lower()
    if "deferred" not in windows and "not currently covered" not in windows:
        errors.append("Windows must be marked deferred/not currently covered")
    if "not enabled" not in optional_solver_ci and "manual" not in optional_solver_ci:
        errors.append("optional solver CI must not be enabled")
    if "not published" not in pypi or "not granted" not in pypi:
        errors.append("PyPI publication must remain not published/not granted")

    for key in [
        "no_default_solver_execution",
        "no_default_upload",
        "no_default_tag_release",
    ]:
        if status.get(key) is not True:
            errors.append(f"{key} must be true")

    return {
        "schema_version": "ci_coverage_status_check.v0.1",
        "status": "passed" if not errors else "failed",
        "errors": errors,
        "status_path": str(STATUS_PATH),
        "current_public_prerelease": status.get("current_public_prerelease"),
        "main_development_version": status.get("main_development_version"),
        "automatic_ci": automatic_ci,
        "deferred": deferred,
        "workflow_audit_status": workflow_audit.get("status"),
        "workflow_platform_coverage": workflow_audit.get("platform_coverage", []),
        "workflow_python_versions": workflow_audit.get("python_versions", []),
        "no_default_solver_execution": status.get("no_default_solver_execution"),
        "no_default_upload": status.get("no_default_upload"),
        "no_default_tag_release": status.get("no_default_tag_release"),
    }


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_CI_COVERAGE_STATUS_REPORT")
    if not report_path:
        return
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    report = build_report()
    _write_report_if_requested(report)
    if report["errors"]:
        for error in report["errors"]:
            print(f"CI COVERAGE STATUS CHECK FAILED: {error}", file=sys.stderr)
        return 1

    print("CI COVERAGE STATUS CHECK PASSED")
    print("AUTOMATIC CI: ubuntu-latest / Python 3.11")
    print("WINDOWS COVERAGE: deferred / not currently covered")
    print("OPTIONAL SOLVER CI: not enabled")
    print("NO DEFAULT TESTPYPI/PYPI UPLOAD")
    print("NO DEFAULT TAG OR RELEASE CREATION")
    print("NO DEFAULT OPTIONAL SOLVER EXECUTION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
