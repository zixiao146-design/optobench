#!/usr/bin/env python3
"""Audit built wheel and sdist contents without publishing them."""

from __future__ import annotations

import json
import os
import sys
import tarfile
import zipfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_VERSION = "0.9.0rc9.dev0"
WHEEL_GLOB = f"optical_spec_agent-{EXPECTED_VERSION}-*.whl"
SDIST_NAME = f"optical_spec_agent-{EXPECTED_VERSION}.tar.gz"
FORBIDDEN_PATH_PARTS = (
    "frontend/node_modules",
    "frontend/dist",
    "frontend/build",
    "frontend/test-results",
    "frontend/playwright-report",
    ".pytest_cache",
    "__pycache__",
    "/tmp/",
    "dist/optical_spec_agent",
)


def _require(condition: bool, message: str, findings: list[str]) -> None:
    if not condition:
        findings.append(message)


def _has_path(paths: list[str], needle: str) -> bool:
    return any(needle in path for path in paths)


def _forbidden_members(paths: list[str]) -> list[str]:
    forbidden: list[str] = []
    for path in paths:
        normalized = path.replace("\\", "/")
        if any(part in normalized for part in FORBIDDEN_PATH_PARTS):
            forbidden.append(path)
    return forbidden


def _wheel_paths(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return sorted(archive.namelist())


def _sdist_paths(path: Path) -> list[str]:
    with tarfile.open(path, "r:gz") as archive:
        return sorted(member.name for member in archive.getmembers())


def _wheel_entry_points(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        entry_points = [
            name for name in archive.namelist() if name.endswith(".dist-info/entry_points.txt")
        ]
        if not entry_points:
            return ""
        return archive.read(entry_points[0]).decode("utf-8")


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_PACKAGE_CONTENTS_REPORT")
    if not report_path:
        return
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def build_report() -> dict[str, Any]:
    findings: list[str] = []
    wheels = sorted(DIST.glob(WHEEL_GLOB))
    sdist = DIST / SDIST_NAME

    _require(bool(wheels), f"built wheel not found; run python -m build first ({WHEEL_GLOB})", findings)
    _require(sdist.exists(), f"built sdist not found; run python -m build first ({SDIST_NAME})", findings)

    wheel_report: dict[str, Any] = {}
    sdist_report: dict[str, Any] = {}

    if wheels:
        wheel = wheels[0]
        wheel_paths = _wheel_paths(wheel)
        entry_points = _wheel_entry_points(wheel)
        for required in [
            "optical_spec_agent/__init__.py",
            "optical_spec_agent/cli/main.py",
            "optical_spec_agent/api/routes.py",
            "optical_spec_agent/api/models.py",
            "optical_spec_agent/materials/",
            "optical_spec_agent/examples/",
            "optical_spec_agent/agents/",
            "optical_spec_agent/optics/",
            "optical_spec_agent/optical_language/",
            ".dist-info/METADATA",
            ".dist-info/entry_points.txt",
        ]:
            _require(_has_path(wheel_paths, required), f"wheel missing {required}", findings)
        _require("optical-spec" in entry_points, "wheel entry_points.txt missing optical-spec", findings)
        forbidden = _forbidden_members(wheel_paths)
        _require(not forbidden, f"wheel contains forbidden generated artifacts: {forbidden[:5]}", findings)
        wheel_report = {
            "path": str(wheel.relative_to(ROOT)),
            "member_count": len(wheel_paths),
            "entry_points_include_optical_spec": "optical-spec" in entry_points,
            "forbidden_members": forbidden,
        }

    if sdist.exists():
        sdist_paths = _sdist_paths(sdist)
        for required in [
            "pyproject.toml",
            "README.md",
            "LICENSE",
            "src/optical_spec_agent/__init__.py",
            "src/optical_spec_agent/cli/main.py",
            "src/optical_spec_agent/api/routes.py",
            "src/optical_spec_agent/materials/",
            "src/optical_spec_agent/examples/",
            "src/optical_spec_agent/agents/",
            "src/optical_spec_agent/optics/",
            "src/optical_spec_agent/optical_language/",
        ]:
            _require(_has_path(sdist_paths, required), f"sdist missing {required}", findings)
        forbidden = _forbidden_members(sdist_paths)
        _require(not forbidden, f"sdist contains forbidden generated artifacts: {forbidden[:5]}", findings)
        sdist_report = {
            "path": str(sdist.relative_to(ROOT)),
            "member_count": len(sdist_paths),
            "forbidden_members": forbidden,
        }

    return {
        "schema_version": "package_contents_audit.v0.1",
        "status": "passed" if not findings else "failed",
        "errors": findings,
        "expected_version": EXPECTED_VERSION,
        "wheel": wheel_report,
        "sdist": sdist_report,
        "upload_performed": False,
        "tag_created": False,
        "release_created": False,
    }


def main() -> int:
    report = build_report()
    _write_report_if_requested(report)
    if report["errors"]:
        for error in report["errors"]:
            print(f"PACKAGE CONTENTS AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    print("PACKAGE CONTENTS AUDIT PASSED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
