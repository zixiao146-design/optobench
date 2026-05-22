#!/usr/bin/env python3
"""Check the machine-readable rc9 release approval gate."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
EXPECTED_SCHEMA = "rc9_release_approval_status.v1"
EXPECTED_VERSION = "0.9.0rc9.dev0"
ALLOWED_APPROVAL_STATUSES = {
    "not_granted",
    "not_approved",
    "pending",
    "pending_maintainer_approval",
}


class CheckError(RuntimeError):
    """Raised for approval-gate validation failures."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CheckError(f"manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CheckError(f"manifest is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CheckError("manifest root must be a JSON object")
    return data


def _project_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)["project"]["version"]


def _package_version() -> str:
    init_text = (ROOT / "src" / "optical_spec_agent" / "__init__.py").read_text(
        encoding="utf-8"
    )
    expected_line = f'__version__ = "{EXPECTED_VERSION}"'
    if expected_line not in init_text:
        raise CheckError(f"package __version__ must remain {EXPECTED_VERSION}")
    return EXPECTED_VERSION


def _require_text(path: Path, phrases: list[str]) -> None:
    if not path.exists():
        raise CheckError(f"required evidence file missing: {path}")
    text = path.read_text(encoding="utf-8")
    missing = [phrase for phrase in phrases if phrase not in text]
    if missing:
        raise CheckError(f"{path} is missing required phrase(s): {missing}")


def _check_git_tag_absent(warnings: list[str]) -> None:
    try:
        result = subprocess.run(
            ["git", "tag", "--list", "v0.9.0rc9"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        warnings.append(f"could not check local git tags: {exc}")
        return

    if result.returncode != 0:
        warnings.append(f"could not check local git tags: {result.stderr.strip()}")
        return
    if result.stdout.strip():
        raise CheckError("local v0.9.0rc9 tag exists; approval gate requires it absent")


def check_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest = _read_json(manifest_path)
    warnings: list[str] = []

    if manifest.get("schema_version") != EXPECTED_SCHEMA:
        raise CheckError(f"schema_version must be {EXPECTED_SCHEMA}")
    if manifest.get("main_development_version") != EXPECTED_VERSION:
        raise CheckError(f"main_development_version must be {EXPECTED_VERSION}")

    project_version = _project_version()
    if project_version != EXPECTED_VERSION:
        raise CheckError(f"pyproject.toml version must remain {EXPECTED_VERSION}")
    package_version = _package_version()

    approvals = manifest.get("approvals")
    if not isinstance(approvals, dict) or not approvals:
        raise CheckError("approvals must be a non-empty object")
    for key, value in approvals.items():
        if value == "approved":
            raise CheckError(f"approval {key} must not be approved")
        if value not in ALLOWED_APPROVAL_STATUSES:
            raise CheckError(f"approval {key} has unsupported status: {value}")

    safety = manifest.get("safety_boundaries")
    if not isinstance(safety, dict) or not safety:
        raise CheckError("safety_boundaries must be a non-empty object")
    for key, value in safety.items():
        if value is not True:
            raise CheckError(f"safety boundary {key} must be true")

    evidence = manifest.get("evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise CheckError("evidence must be a non-empty object")
    for key, relative_path in evidence.items():
        if not isinstance(relative_path, str):
            raise CheckError(f"evidence {key} must be a path string")
        path = ROOT / relative_path
        if not path.exists():
            raise CheckError(f"evidence file missing for {key}: {relative_path}")

    _require_text(
        ROOT / "docs" / "rc9_release_draft_approval_review.md",
        [
            "review status: pending maintainer approval",
            "rc9 release draft approval: not granted",
            "version switch from 0.9.0rc9.dev0 to 0.9.0rc9: not approved",
        ],
    )
    _require_text(
        ROOT / "docs" / "rc9_version_switch_preflight_checklist.md",
        [
            "This checklist does not approve the version switch",
            "future approved version-switch task only",
        ],
    )
    _check_git_tag_absent(warnings)

    return {
        "schema_version": manifest["schema_version"],
        "status": "passed",
        "checked_manifest": str(manifest_path.relative_to(ROOT) if manifest_path.is_relative_to(ROOT) else manifest_path),
        "main_development_version": manifest["main_development_version"],
        "project_version": project_version,
        "package_version": package_version,
        "approvals_pending": True,
        "no_version_switch_performed": True,
        "no_tag_created": True,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Approval status manifest path")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path

    try:
        summary = check_manifest(manifest_path)
    except CheckError as exc:
        print(f"RC9 RELEASE APPROVAL STATUS CHECK FAILED: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2, sort_keys=True))
    if not args.json:
        print("RC9 RELEASE APPROVAL STATUS CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
