#!/usr/bin/env python3
"""Audit Python packaging metadata without publication side effects.

This script is intentionally local-only. It does not access the network,
upload packages, create tags/releases, run solvers, or call external LLMs.
"""

from __future__ import annotations

import json
import os
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_VERSION = "0.9.0rc9.dev0"
FORBIDDEN_SOLVER_DEPENDENCIES = {
    "meep",
    "gmsh",
    "mpb",
    "optiland",
    "elmer",
    "comsol",
    "zemax",
    "lumerical",
}
FORBIDDEN_FRONTEND_DEPENDENCIES = {
    "react",
    "vite",
    "node",
    "npm",
    "typescript",
    "playwright",
    "@vitejs",
}


def _load_pyproject() -> dict[str, Any]:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)


def _dependency_name(requirement: str) -> str:
    # Keep this simple and deterministic; enough for guarding obvious runtime
    # dependency drift without becoming a full packaging parser.
    normalized = requirement.strip().lower()
    for separator in ("[", "<", ">", "=", "!", "~", ";", " "):
        normalized = normalized.split(separator, 1)[0]
    return normalized.replace("_", "-")


def _contains_forbidden_name(requirement: str, forbidden: set[str]) -> bool:
    name = _dependency_name(requirement)
    lowered = requirement.lower()
    return any(token in {name, lowered} or token in lowered for token in forbidden)


def _require(condition: bool, message: str, findings: list[str]) -> None:
    if not condition:
        findings.append(message)


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_PACKAGING_METADATA_REPORT")
    if not report_path:
        return
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_report() -> dict[str, Any]:
    findings: list[str] = []
    pyproject = _load_pyproject()
    project = pyproject.get("project", {})

    default_dependencies = list(project.get("dependencies", []))
    optional_dependencies = project.get("optional-dependencies", {})
    classifiers = list(project.get("classifiers", []))
    readme = project.get("readme")
    license_metadata = project.get("license") or project.get("license-files")
    scripts = project.get("scripts", {})

    forbidden_solver_defaults = [
        dep
        for dep in default_dependencies
        if _contains_forbidden_name(dep, FORBIDDEN_SOLVER_DEPENDENCIES)
    ]
    forbidden_frontend_defaults = [
        dep
        for dep in default_dependencies
        if _contains_forbidden_name(dep, FORBIDDEN_FRONTEND_DEPENDENCIES)
    ]

    _require(project.get("name") == "optical-spec-agent", "project.name drifted", findings)
    _require(
        project.get("version") == EXPECTED_VERSION,
        f"project.version must be {EXPECTED_VERSION}",
        findings,
    )
    _require(bool(project.get("description")), "project.description missing", findings)
    _require(bool(readme), "project.readme missing", findings)
    if isinstance(readme, str):
        readme_path = ROOT / readme
    elif isinstance(readme, dict) and "file" in readme:
        readme_path = ROOT / str(readme["file"])
    else:
        readme_path = ROOT / "README.md"
    _require(readme_path.exists(), f"README path missing: {readme_path.name}", findings)
    _require(
        readme_path.exists() and readme_path.read_text(encoding="utf-8").strip() != "",
        "README is empty",
        findings,
    )
    _require(bool(project.get("requires-python")), "project.requires-python missing", findings)
    _require(bool(license_metadata), "project license metadata missing", findings)
    _require((ROOT / "LICENSE").exists(), "LICENSE file missing", findings)
    _require(
        (ROOT / "LICENSE").exists()
        and (ROOT / "LICENSE").read_text(encoding="utf-8").strip() != "",
        "LICENSE file is empty",
        findings,
    )
    _require(
        scripts.get("optical-spec") == "optical_spec_agent.cli.main:app",
        "optical-spec console script drifted",
        findings,
    )
    _require(not forbidden_solver_defaults, "default dependencies include solver/proprietary packages", findings)
    _require(not forbidden_frontend_defaults, "default dependencies include frontend packages", findings)
    _require(isinstance(optional_dependencies, dict), "optional-dependencies must be a table", findings)
    for group, deps in optional_dependencies.items():
        _require(isinstance(deps, list), f"optional dependency group {group} must be a list", findings)

    classifier_summary = {
        "present": bool(classifiers),
        "has_development_status": any("Development Status" in item for item in classifiers),
        "has_license": any("License" in item for item in classifiers),
        "has_programming_language": any("Programming Language" in item for item in classifiers),
    }

    report = {
        "schema_version": "packaging_metadata_audit.v0.1",
        "status": "passed" if not findings else "failed",
        "errors": findings,
        "project_name": project.get("name"),
        "project_version": project.get("version"),
        "readme": readme,
        "readme_exists": readme_path.exists(),
        "requires_python": project.get("requires-python"),
        "license_metadata_present": bool(license_metadata),
        "license_file_exists": (ROOT / "LICENSE").exists(),
        "console_script": scripts.get("optical-spec"),
        "default_dependencies": default_dependencies,
        "optional_dependency_groups": sorted(optional_dependencies),
        "classifiers": classifier_summary,
        "forbidden_solver_default_dependencies_found": forbidden_solver_defaults,
        "forbidden_frontend_default_dependencies_found": forbidden_frontend_defaults,
        "default_external_solver_required": False,
        "default_external_llm_required": False,
        "default_proprietary_solver_required": False,
        "default_frontend_dependency_required": False,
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
            print(f"PACKAGING METADATA AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    print("PACKAGING METADATA AUDIT PASSED")
    print("NO SOLVER DEPENDENCY REQUIRED BY DEFAULT")
    print("NO FRONTEND DEPENDENCY REQUIRED BY DEFAULT")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
