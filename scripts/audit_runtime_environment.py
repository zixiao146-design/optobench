#!/usr/bin/env python3
"""Audit the current runtime environment without publication side effects.

This script is intentionally local-only. It does not access the network,
upload packages, create tags/releases, run solvers, or call external LLMs.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import os
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_VERSION = "0.9.0rc9.dev0"
RUNTIME_MODULES = ("pydantic", "fastapi", "typer", "rich", "uvicorn")
SOLVER_MODULES = ("meep", "gmsh", "mpb", "optiland", "elmer")


def _load_pyproject() -> dict[str, Any]:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)


def _import_status(module_name: str) -> dict[str, Any]:
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # pragma: no cover - exercised by env differences
        return {"available": False, "error": type(exc).__name__}
    return {
        "available": True,
        "module_file": str(getattr(module, "__file__", "")),
    }


def _metadata_version(distribution: str) -> str | None:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


def _require(condition: bool, message: str, findings: list[str]) -> None:
    if not condition:
        findings.append(message)


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_RUNTIME_ENVIRONMENT_REPORT")
    if not report_path:
        return
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_report() -> dict[str, Any]:
    findings: list[str] = []
    pyproject = _load_pyproject()
    project = pyproject.get("project", {})

    import optical_spec_agent

    runtime_imports = {name: _import_status(name) for name in RUNTIME_MODULES}
    solver_specs = {
        name: importlib.util.find_spec(name) is not None  # type: ignore[attr-defined]
        for name in SOLVER_MODULES
    }
    cli_path = shutil.which("optical-spec")
    metadata_version = _metadata_version("optical-spec-agent")

    _require(project.get("version") == EXPECTED_VERSION, "pyproject version drifted", findings)
    _require(
        getattr(optical_spec_agent, "__version__", None) == EXPECTED_VERSION,
        "optical_spec_agent.__version__ drifted",
        findings,
    )
    _require(
        str(project.get("requires-python", "")).startswith(">=3.11"),
        "requires-python must remain >=3.11",
        findings,
    )
    for module_name, status in runtime_imports.items():
        _require(status["available"], f"runtime dependency import failed: {module_name}", findings)

    report = {
        "schema_version": "runtime_environment_audit.v0.1",
        "status": "passed" if not findings else "failed",
        "errors": findings,
        "python_executable": sys.executable,
        "python_version": sys.version.split()[0],
        "requires_python": project.get("requires-python"),
        "project_version": project.get("version"),
        "package_version": getattr(optical_spec_agent, "__version__", None),
        "installed_distribution_version": metadata_version,
        "optical_spec_cli_path": cli_path,
        "optical_spec_cli_available": cli_path is not None,
        "runtime_dependency_imports": runtime_imports,
        "solver_modules_present_but_not_required": {
            name: present for name, present in solver_specs.items() if present
        },
        "solver_modules_required_for_import": False,
        "frontend_dependencies_required_for_python_import": False,
        "external_llm_required_for_import": False,
        "solver_execution_performed": False,
        "upload_performed": False,
        "tag_created": False,
        "release_created": False,
    }
    return report


def main() -> int:
    report = build_report()
    _write_report_if_requested(report)
    if report["errors"]:
        for error in report["errors"]:
            print(f"RUNTIME ENVIRONMENT AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    print("RUNTIME ENVIRONMENT AUDIT PASSED")
    print(f"PYTHON VERSION: {report['python_version']}")
    print("NO SOLVER DEPENDENCY REQUIRED FOR IMPORT")
    print("NO FRONTEND DEPENDENCY REQUIRED FOR PYTHON IMPORT")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
