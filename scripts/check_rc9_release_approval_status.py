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
EXPECTED_SCHEMA = "rc9_release_approval_status.v4"
EXPECTED_VERSION = "0.9.0rc9"
VERSION_SWITCH_APPROVAL = "I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9."
RELEASE_DRAFT_APPROVAL = "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent."
TAG_CREATION_APPROVAL = "I approve creating tag v0.9.0rc9 for optical-spec-agent."
VERSION_SWITCH_KEY = "version_switch_to_0_9_0rc9"
RELEASE_DRAFT_KEY = "rc9_release_draft"
TAG_CREATION_KEY = "tag_creation_v0_9_0rc9"
APPROVED_KEYS = {VERSION_SWITCH_KEY, RELEASE_DRAFT_KEY}
MANUAL_TAG_STATUS = "approved_pending_manual_creation"
ALLOWED_APPROVAL_STATUSES = {
    "approved",
    "approved_pending_manual_creation",
    "approved_for_manual_creation",
    "not_granted",
    "not_approved",
    "pending",
    "pending_maintainer_approval",
}
MUST_NOT_BE_APPROVED = {
    "github_release_v0_9_0rc9",
    "testpypi_upload_0_9_0rc9",
    "pypi_publication",
    "v1_0_0_release",
    "optional_solver_execution",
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


def _assert_approval_record(manifest: dict[str, Any]) -> None:
    records = manifest.get("approval_records")
    if not isinstance(records, dict):
        raise CheckError("approval_records must be an object")
    version_relative = records.get(VERSION_SWITCH_KEY)
    if version_relative != "docs/rc9_version_switch_approval_2026-05-22.md":
        raise CheckError(
            f"approval_records.{VERSION_SWITCH_KEY} must point to the version switch approval record"
        )
    _require_text(
        ROOT / version_relative,
        [
            VERSION_SWITCH_APPROVAL,
            "version switch approval: granted",
            "approved target version: 0.9.0rc9",
            "v0.9.0rc9 tag creation: not approved",
            "GitHub release creation: not approved",
            "TestPyPI " "upload: not approved",
            "PyPI publication: not approved",
            "v1.0.0 release approval: not granted",
        ],
    )
    release_relative = records.get(RELEASE_DRAFT_KEY)
    if release_relative != "docs/rc9_release_draft_approval_2026-05-22.md":
        raise CheckError(
            f"approval_records.{RELEASE_DRAFT_KEY} must point to the release draft approval record"
        )
    _require_text(
        ROOT / release_relative,
        [
            RELEASE_DRAFT_APPROVAL,
            "rc9 release draft approval: granted",
            "approval scope: release draft preparation only",
            "package version: 0.9.0rc9",
            "v0.9.0rc9 tag creation: not approved",
            "GitHub release creation: not approved",
            "TestPyPI " "upload: not approved",
            "PyPI publication: not approved",
            "v1.0.0 release approval: not granted",
            "optional solver execution: not approved",
        ],
    )
    tag_relative = records.get(TAG_CREATION_KEY)
    if tag_relative != "docs/rc9_tag_creation_approval_2026-05-22.md":
        raise CheckError(
            f"approval_records.{TAG_CREATION_KEY} must point to the tag creation approval record"
        )
    _require_text(
        ROOT / tag_relative,
        [
            TAG_CREATION_APPROVAL,
            "tag creation approval: granted for manual maintainer action",
            "automation tag creation: not allowed by project policy",
            "package version: 0.9.0rc9",
            "target tag: v0.9.0rc9",
            "v0.9.0rc9 tag: not created by this task",
            "This approval record does not create a tag",
            "This approval record does not push a tag",
            "GitHub release creation: not approved",
            "TestPyPI " "upload: not approved",
            "PyPI publication: not approved",
            "v1.0.0 release approval: not granted",
            "optional solver execution: not approved",
        ],
    )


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
    if manifest.get("package_version") != EXPECTED_VERSION:
        raise CheckError(f"package_version must be {EXPECTED_VERSION}")
    if manifest.get("review_status") != "tag_creation_approved_pending_manual_creation":
        raise CheckError("review_status must be tag_creation_approved_pending_manual_creation")

    project_version = _project_version()
    if project_version != EXPECTED_VERSION:
        raise CheckError(f"pyproject.toml version must be {EXPECTED_VERSION}")
    package_version = _package_version()

    approvals = manifest.get("approvals")
    if not isinstance(approvals, dict) or not approvals:
        raise CheckError("approvals must be a non-empty object")
    for approved_key in APPROVED_KEYS:
        if approvals.get(approved_key) != "approved":
            raise CheckError(f"{approved_key} must be approved")
    if approvals.get(TAG_CREATION_KEY) != MANUAL_TAG_STATUS:
        raise CheckError(f"{TAG_CREATION_KEY} must be {MANUAL_TAG_STATUS}")
    for key, value in approvals.items():
        if value not in ALLOWED_APPROVAL_STATUSES:
            raise CheckError(f"approval {key} has unsupported status: {value}")
        if key in MUST_NOT_BE_APPROVED and value == "approved":
            raise CheckError(f"approval {key} must not be approved")
        if key not in APPROVED_KEYS and value == "approved":
            raise CheckError(f"only {sorted(APPROVED_KEYS)} may be approved")
        if key != TAG_CREATION_KEY and value in {
            "approved_pending_manual_creation",
            "approved_for_manual_creation",
        }:
            raise CheckError(f"manual tag approval status is only valid for {TAG_CREATION_KEY}")

    safety = manifest.get("safety_boundaries")
    if not isinstance(safety, dict) or not safety:
        raise CheckError("safety_boundaries must be a non-empty object")
    for key, value in safety.items():
        if value is not True:
            raise CheckError(f"safety boundary {key} must be true")
    if safety.get("version_switch_performed") is not True:
        raise CheckError("version_switch_performed must be true")
    if safety.get("release_draft_preparation_approved") is not True:
        raise CheckError("release_draft_preparation_approved must be true")
    if safety.get("tag_creation_approved_for_manual_maintainer_action") is not True:
        raise CheckError("tag_creation_approved_for_manual_maintainer_action must be true")
    if safety.get("no_automation_tag_creation") is not True:
        raise CheckError("no_automation_tag_creation must be true")

    evidence = manifest.get("evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise CheckError("evidence must be a non-empty object")
    for key, relative_path in evidence.items():
        if not isinstance(relative_path, str):
            raise CheckError(f"evidence {key} must be a path string")
        path = ROOT / relative_path
        if not path.exists():
            raise CheckError(f"evidence file missing for {key}: {relative_path}")

    _assert_approval_record(manifest)
    _require_text(
        ROOT / "docs" / "rc9_release_draft_approval_review.md",
        [
            "review status: release draft approval granted",
            "rc9 release draft approval: granted",
            "version switch approval: granted and performed",
        ],
    )
    _require_text(
        ROOT / "docs" / "rc9_version_switch_preflight_checklist.md",
        [
            "Version switch approval has now been recorded",
            "This checklist does not approve tag creation",
        ],
    )
    _require_text(
        ROOT / "docs" / "versioning_policy.md",
        ["Do not create release tags or GitHub releases from automation in this repo."],
    )
    _require_text(
        ROOT / "docs" / "rc9_manual_tag_creation_packet.md",
        [
            "Codex / automation must not create the tag",
            "Manual maintainer commands, do not run from automation",
            "git tag -a v0.9.0rc9",
            "GitHub release creation: not approved",
            "TestPyPI " "upload remains not approved",
            "PyPI publication: not approved",
        ],
    )
    _check_git_tag_absent(warnings)

    return {
        "schema_version": manifest["schema_version"],
        "status": "passed",
        "checked_manifest": str(manifest_path.relative_to(ROOT) if manifest_path.is_relative_to(ROOT) else manifest_path),
        "manifest_package_version": manifest["package_version"],
        "project_version": project_version,
        "package_version": package_version,
        "version_switch_approved": True,
        "version_switch_performed": True,
        "rc9_release_draft_approved": True,
        "tag_creation_approved_pending_manual_creation": True,
        "automation_tag_creation_allowed": False,
        "no_tag_created": True,
        "no_github_release_created": True,
        "no_upload_performed": True,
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
