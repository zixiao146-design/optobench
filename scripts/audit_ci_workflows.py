#!/usr/bin/env python3
"""Audit GitHub Actions workflows for rc9 CI/platform safety boundaries.

The audit is intentionally local-only. It scans workflow files without network
access and does not upload packages, create tags/releases, run solvers, or call
external LLMs.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(os.environ.get("OSA_CI_WORKFLOW_ROOT", Path(__file__).resolve().parents[1]))
WORKFLOW_DIR = Path(
    os.environ.get("OSA_CI_WORKFLOW_DIR", ROOT / ".github" / "workflows")
)

OPTIONAL_EXECUTION_MARKERS = [
    "OSA_RUN_OPTIONAL_GMSH_VALIDATION=1",
    "OSA_RUN_OPTIONAL_MEEP_VALIDATION=1",
    "OSA_RUN_OPTIONAL_MPB_VALIDATION=1",
    "OSA_RUN_OPTIONAL_OPTILAND_VALIDATION=1",
    "OSA_RUN_OPTIONAL_ELMER_VALIDATION=1",
    "OSA_ENABLE_EXTERNAL_LLM=1",
]


def _workflow_files(workflow_dir: Path = WORKFLOW_DIR) -> list[Path]:
    if not workflow_dir.exists():
        return []
    return sorted(
        path
        for path in workflow_dir.iterdir()
        if path.is_file() and path.suffix in {".yml", ".yaml"}
    )


def _is_automatic_workflow(text: str) -> bool:
    return bool(re.search(r"^\s*(push|pull_request)\s*:", text, flags=re.MULTILINE))


def _has_workflow_dispatch(text: str) -> bool:
    return bool(re.search(r"^\s*workflow_dispatch\s*:", text, flags=re.MULTILINE))


def _workflow_name(text: str, fallback: str) -> str:
    match = re.search(r"^\s*name\s*:\s*(.+?)\s*$", text, flags=re.MULTILINE)
    return match.group(1).strip().strip("'\"") if match else fallback


def _runs_on_values(text: str) -> list[str]:
    return sorted(set(re.findall(r"runs-on\s*:\s*([^\n#]+)", text)))


def _python_versions(text: str) -> list[str]:
    return sorted(set(re.findall(r"python-version\s*:\s*['\"]?([^'\"\n]+)", text)))


def _contains_git_tag_creation(text: str) -> bool:
    lowered = text.lower()
    return bool(re.search(r"(^|\s)git\s+tag(\s|$)", lowered))


def _contains_tag_push(text: str) -> bool:
    lowered = text.lower()
    return "git push origin v" in lowered or "git push --tags" in lowered


def _audit_workflow(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    lowered = text.lower()
    automatic = _is_automatic_workflow(text)
    manual = _has_workflow_dispatch(text)
    errors: list[str] = []

    if automatic:
        forbidden_automatic = [
            ("twine upload", "automatic workflow contains twine upload"),
            (
                "pypa/gh-action-pypi-publish",
                "automatic workflow contains PyPI/TestPyPI publish action",
            ),
            ("gh release create", "automatic workflow creates a GitHub release"),
        ]
        for phrase, message in forbidden_automatic:
            if phrase in lowered:
                errors.append(message)
        if _contains_git_tag_creation(text) or _contains_tag_push(text):
            errors.append("automatic workflow creates or pushes a git tag")

    for marker in OPTIONAL_EXECUTION_MARKERS:
        if marker in text:
            errors.append(f"workflow sets optional execution marker by default: {marker}")

    uses_pypi_publish_action = "pypa/gh-action-pypi-publish" in lowered
    if uses_pypi_publish_action:
        if not manual:
            errors.append("TestPyPI/PyPI publish action must be workflow_dispatch only")
        if automatic:
            errors.append("TestPyPI/PyPI publish action must not run on push/pull_request")
        if "UPLOAD_TESTPYPI" not in text:
            errors.append("TestPyPI publish workflow must require UPLOAD_TESTPYPI input")

    creates_release = "gh release create" in lowered
    if creates_release:
        if not manual:
            errors.append("GitHub release creation must be workflow_dispatch only")
        if automatic:
            errors.append("GitHub release creation must not run on push/pull_request")
        if "CREATE_PRERELEASE" not in text:
            errors.append("GitHub release creation must require CREATE_PRERELEASE input")

    if path.name == "release-dry-run.yml":
        if not manual or automatic:
            errors.append("release-dry-run workflow must be manual-only")
        if "twine upload" in lowered:
            errors.append("release-dry-run must not upload distributions")
        if uses_pypi_publish_action or creates_release:
            errors.append("release-dry-run must not publish or create releases")
        if _contains_git_tag_creation(text) or _contains_tag_push(text):
            errors.append("release-dry-run must not create or push tags")

    name_lower = _workflow_name(text, path.name).lower()
    benchmark_like = path.name in {"benchmarks.yml", "test.yml"} or "benchmark" in name_lower
    if benchmark_like and (automatic or not manual):
        errors.append("benchmark/extended workflow must remain workflow_dispatch-only")

    return {
        "file": str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path),
        "name": _workflow_name(text, path.name),
        "automatic": automatic,
        "manual_workflow_dispatch": manual,
        "runs_on": _runs_on_values(text),
        "python_versions": _python_versions(text),
        "contains_twine_check": "twine check" in lowered,
        "contains_twine_upload": "twine upload" in lowered,
        "contains_pypi_publish_action": uses_pypi_publish_action,
        "contains_gh_release_create": creates_release,
        "contains_git_tag_creation": _contains_git_tag_creation(text),
        "contains_tag_push": _contains_tag_push(text),
        "errors": errors,
    }


def build_report(workflow_dir: Path = WORKFLOW_DIR) -> dict[str, Any]:
    workflows = [_audit_workflow(path) for path in _workflow_files(workflow_dir)]
    errors = [
        f"{workflow['file']}: {error}"
        for workflow in workflows
        for error in workflow["errors"]
    ]
    automatic_workflows = [workflow for workflow in workflows if workflow["automatic"]]
    manual_workflows = [
        workflow for workflow in workflows if workflow["manual_workflow_dispatch"]
    ]
    platform_coverage = sorted(
        {
            runs_on.strip().strip("'\"")
            for workflow in workflows
            for runs_on in workflow["runs_on"]
        }
    )
    python_versions = sorted(
        {
            version.strip().strip("'\"")
            for workflow in workflows
            for version in workflow["python_versions"]
        }
    )
    return {
        "schema_version": "ci_workflow_audit.v0.1",
        "status": "passed" if not errors else "failed",
        "errors": errors,
        "workflow_dir": str(workflow_dir),
        "workflow_count": len(workflows),
        "automatic_workflow_count": len(automatic_workflows),
        "manual_workflow_count": len(manual_workflows),
        "platform_coverage": platform_coverage,
        "python_versions": python_versions,
        "automatic_ci_uploads_by_default": False if not errors else None,
        "automatic_ci_creates_tags_or_releases_by_default": False if not errors else None,
        "automatic_ci_runs_optional_solvers_by_default": False if not errors else None,
        "workflows": workflows,
    }


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_CI_WORKFLOW_AUDIT_REPORT")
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
            print(f"CI WORKFLOW AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    print("CI WORKFLOW AUDIT PASSED")
    print(f"WORKFLOWS CHECKED: {report['workflow_count']}")
    print(f"PLATFORM COVERAGE: {', '.join(report['platform_coverage'])}")
    print(f"PYTHON VERSIONS: {', '.join(report['python_versions'])}")
    print("NO DEFAULT TESTPYPI/PYPI UPLOAD")
    print("NO DEFAULT TAG OR RELEASE CREATION")
    print("NO DEFAULT OPTIONAL SOLVER EXECUTION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
