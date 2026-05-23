#!/usr/bin/env python3
"""Check the machine-readable rc9 release approval gate."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
EXPECTED_SCHEMA = "rc9_release_approval_status.v7"
EXPECTED_VERSION = "0.9.0rc9"
EXPECTED_TAG = "v0.9.0rc9"
TESTPYPI_UPLOAD = "TestPyPI " + "upload"
VERSION_SWITCH_APPROVAL = "I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9."
RELEASE_DRAFT_APPROVAL = "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent."
TAG_CREATION_APPROVAL = "I approve creating tag v0.9.0rc9 for optical-spec-agent."
GITHUB_RELEASE_APPROVAL = (
    "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent."
)
VERSION_SWITCH_KEY = "version_switch_to_0_9_0rc9"
RELEASE_DRAFT_KEY = "rc9_release_draft"
TAG_CREATION_KEY = "tag_creation_v0_9_0rc9"
GITHUB_RELEASE_KEY = "github_release_v0_9_0rc9"
APPROVED_KEYS = {VERSION_SWITCH_KEY, RELEASE_DRAFT_KEY}
TAG_VERIFIED_STATUS = "manually_created_and_verified"
GITHUB_RELEASE_VERIFIED_STATUS = "manually_created_and_verified"
ALLOWED_APPROVAL_STATUSES = {
    "approved",
    "approved_pending_manual_creation",
    "approved_for_manual_creation",
    TAG_VERIFIED_STATUS,
    GITHUB_RELEASE_VERIFIED_STATUS,
    "not_granted",
    "not_approved",
    "pending",
    "pending_maintainer_approval",
}
MUST_NOT_BE_APPROVED = {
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


def _require_text(path: Path, phrases: list[str]) -> None:
    if not path.exists():
        raise CheckError(f"required evidence file missing: {path}")
    text = path.read_text(encoding="utf-8")
    missing = [phrase for phrase in phrases if phrase not in text]
    if missing:
        raise CheckError(f"{path} is missing required phrase(s): {missing}")


def _assert_approval_records(manifest: dict[str, Any]) -> None:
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
            f"{TESTPYPI_UPLOAD}: not approved",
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
            f"{TESTPYPI_UPLOAD}: not approved",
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
            f"{TESTPYPI_UPLOAD}: not approved",
            "PyPI publication: not approved",
            "v1.0.0 release approval: not granted",
            "optional solver execution: not approved",
        ],
    )

    release_relative = records.get(GITHUB_RELEASE_KEY)
    if release_relative != "docs/rc9_github_release_creation_approval_2026-05-22.md":
        raise CheckError(
            f"approval_records.{GITHUB_RELEASE_KEY} must point to the GitHub release approval record"
        )
    _require_text(
        ROOT / release_relative,
        [
            GITHUB_RELEASE_APPROVAL,
            "GitHub release creation approval: granted for manual maintainer action",
            "automation GitHub release creation: not allowed by project policy",
            "package version: 0.9.0rc9",
            "target release: v0.9.0rc9",
            "GitHub release: not created by this task",
            "This approval record does not create a GitHub release",
            "This approval record does not run any release creation command",
            f"{TESTPYPI_UPLOAD}: not approved",
            "PyPI publication: not approved",
            "v1.0.0 release approval: not granted",
            "optional solver execution: not approved",
        ],
    )


def _assert_operation_records(manifest: dict[str, Any]) -> None:
    records = manifest.get("operation_records")
    if not isinstance(records, dict):
        raise CheckError("operation_records must be an object")
    tag_relative = records.get(TAG_CREATION_KEY)
    if tag_relative != "docs/rc9_tag_creation_verification_2026-05-22.md":
        raise CheckError(
            f"operation_records.{TAG_CREATION_KEY} must point to the tag verification record"
        )
    _require_text(
        ROOT / tag_relative,
        [
            "rc9 Tag Creation Verification - 2026-05-22",
            "tag creation method: manual maintainer action",
            "automation tag creation: not performed",
            "package version: 0.9.0rc9",
            "target tag: v0.9.0rc9",
            "local tag: present",
            "remote tag: present",
            "GitHub release: not created",
            f"{TESTPYPI_UPLOAD}: not performed",
            "PyPI publication: not published",
            "This record does not create or modify the tag",
            "This record does not create a GitHub release",
            f"This record does not authorize {TESTPYPI_UPLOAD}",
            "This record does not authorize PyPI publication",
        ],
    )

    release_relative = records.get(GITHUB_RELEASE_KEY)
    if release_relative != "docs/rc9_github_release_verification_2026-05-22.md":
        raise CheckError(
            f"operation_records.{GITHUB_RELEASE_KEY} must point to the GitHub release verification record"
        )
    _require_text(
        ROOT / release_relative,
        [
            "rc9 GitHub Release Verification - 2026-05-22",
            "GitHub Release creation method: manual maintainer action",
            "automation GitHub Release creation: not performed",
            "automation GitHub Release modification: not performed",
            "package version: 0.9.0rc9",
            "target release: v0.9.0rc9",
            "local tag: present",
            "remote tag: present",
            "GitHub Release: present",
            "GitHub Release prerelease: true",
            f"{TESTPYPI_UPLOAD}: not performed",
            "PyPI publication: not published",
            "This record does not create or modify the GitHub Release",
            f"This record does not authorize {TESTPYPI_UPLOAD}",
            "This record does not authorize PyPI publication",
        ],
    )

def _assert_manual_operation_packets(manifest: dict[str, Any]) -> None:
    packets = manifest.get("manual_operation_packets")
    if not isinstance(packets, dict):
        raise CheckError("manual_operation_packets must be an object")
    tag_relative = packets.get(TAG_CREATION_KEY)
    if tag_relative != "docs/rc9_manual_tag_creation_packet.md":
        raise CheckError(
            f"manual_operation_packets.{TAG_CREATION_KEY} must point to the manual tag packet"
        )
    _require_text(
        ROOT / tag_relative,
        [
            "rc9 Manual Tag Creation Packet",
            "Codex / automation must not create the tag",
            "Maintainer must execute tag commands manually",
            "Manual maintainer commands, do not run from automation",
        ],
    )

    release_relative = packets.get(GITHUB_RELEASE_KEY)
    if release_relative != "docs/rc9_manual_github_release_creation_packet.md":
        raise CheckError(
            f"manual_operation_packets.{GITHUB_RELEASE_KEY} must point to the manual GitHub release packet"
        )
    _require_text(
        ROOT / release_relative,
        [
            "rc9 Manual GitHub Release Creation Packet",
            "Codex / automation must not create the GitHub Release",
            "Maintainer must execute release creation manually",
            "Manual maintainer commands, do not run from automation",
        ],
    )

    body_packet = packets.get("github_release_body_correction")
    if body_packet != "docs/rc9_manual_github_release_body_correction_packet.md":
        raise CheckError(
            "manual_operation_packets.github_release_body_correction must point to the body correction packet"
        )
    _require_text(
        ROOT / body_packet,
        [
            "rc9 Manual GitHub Release Body Correction Packet",
            "Codex / automation must not edit the GitHub Release",
            "Maintainer must update the release body manually",
            "Manual maintainer commands, do not run from automation",
            "GitHub Release body correction remains manual-only",
        ],
    )


def _git(args: list[str], warnings: list[str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        warnings.append(f"could not run git {' '.join(args)}: {exc}")
        return None


def _check_local_git_tag(warnings: list[str]) -> tuple[bool, str | None]:
    result = _git(["tag", "--list", EXPECTED_TAG], warnings)
    if result is None:
        return False, None
    if result.returncode != 0:
        warnings.append(f"could not check local git tag: {result.stderr.strip()}")
        return False, None
    if result.stdout.strip() != EXPECTED_TAG:
        raise CheckError(f"local {EXPECTED_TAG} tag must be present")

    commit_result = _git(["rev-list", "-n", "1", EXPECTED_TAG], warnings)
    if commit_result is None:
        return True, None
    if commit_result.returncode != 0:
        raise CheckError(f"could not resolve {EXPECTED_TAG}: {commit_result.stderr.strip()}")
    tagged_commit = commit_result.stdout.strip()
    if not tagged_commit:
        raise CheckError(f"{EXPECTED_TAG} did not resolve to a commit")
    return True, tagged_commit


def _check_remote_git_tag(
    *,
    warnings: list[str],
    require_remote_tag: bool,
) -> tuple[bool, str | None, str | None]:
    result = _git(["ls-remote", "--tags", "origin", EXPECTED_TAG], warnings)
    if result is None:
        if require_remote_tag:
            raise CheckError("could not check remote tag and --require-remote-tag was set")
        return False, None, None
    if result.returncode != 0:
        message = f"could not check remote tag: {result.stderr.strip()}"
        if require_remote_tag:
            raise CheckError(message)
        warnings.append(message)
        return False, None, None

    remote_ref = result.stdout.strip() or None
    remote_present = bool(remote_ref)
    if require_remote_tag and not remote_present:
        raise CheckError(f"remote {EXPECTED_TAG} tag must be present")

    peeled_result = _git(["ls-remote", "--tags", "origin", f"{EXPECTED_TAG}^{{}}"], warnings)
    peeled_ref: str | None = None
    if peeled_result is not None and peeled_result.returncode == 0:
        peeled_ref = peeled_result.stdout.strip() or None
    elif peeled_result is not None:
        warnings.append(f"could not check remote peeled tag: {peeled_result.stderr.strip()}")

    return remote_present, remote_ref, peeled_ref


def _check_github_release_present(
    *,
    warnings: list[str],
    require_github_release_present: bool,
) -> tuple[bool, str | None, str | None, bool | None]:
    try:
        result = subprocess.run(
            ["gh", "release", "view", EXPECTED_TAG, "--json", "tagName,isPrerelease,url,name"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        message = f"could not check GitHub release state: {exc}"
        if require_github_release_present:
            raise CheckError(message) from exc
        warnings.append(message)
        return False, None, None, None

    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        message = f"could not confirm GitHub release presence: {output}"
        if require_github_release_present:
            raise CheckError(message)
        warnings.append(message)
        return False, output, None, None
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        message = f"GitHub release JSON could not be parsed: {exc}"
        if require_github_release_present:
            raise CheckError(message) from exc
        warnings.append(message)
        return True, output, None, None

    if payload.get("tagName") != EXPECTED_TAG:
        raise CheckError(f"GitHub release tagName must be {EXPECTED_TAG}")
    release_url = payload.get("url")
    is_prerelease = payload.get("isPrerelease")
    return True, output, release_url, is_prerelease


def _check_github_release_absent(
    *,
    warnings: list[str],
    require_github_release_absent: bool,
) -> tuple[bool, str | None]:
    try:
        result = subprocess.run(
            ["gh", "release", "view", EXPECTED_TAG],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        message = f"could not check GitHub release state: {exc}"
        if require_github_release_absent:
            raise CheckError(message) from exc
        warnings.append(message)
        return False, None

    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0:
        message = f"GitHub release {EXPECTED_TAG} exists"
        if require_github_release_absent:
            raise CheckError(message)
        warnings.append(message)
        return False, output
    if "release not found" in output.lower() or "not found" in output.lower():
        return True, output
    message = f"could not confirm GitHub release absence: {output}"
    if require_github_release_absent:
        raise CheckError(message)
    warnings.append(message)
    return False, output


def check_manifest(
    manifest_path: Path,
    *,
    require_remote_tag: bool = False,
    require_github_release_absent: bool = False,
    require_github_release_present: bool = False,
) -> dict[str, Any]:
    manifest = _read_json(manifest_path)
    warnings: list[str] = []

    if manifest.get("schema_version") != EXPECTED_SCHEMA:
        raise CheckError(f"schema_version must be {EXPECTED_SCHEMA}")
    if manifest.get("package_version") != EXPECTED_VERSION:
        raise CheckError(f"package_version must be {EXPECTED_VERSION}")
    if manifest.get("review_status") != "github_release_manually_created_and_verified":
        raise CheckError("review_status must be github_release_manually_created_and_verified")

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
    if approvals.get(TAG_CREATION_KEY) != TAG_VERIFIED_STATUS:
        raise CheckError(f"{TAG_CREATION_KEY} must be {TAG_VERIFIED_STATUS}")
    if approvals.get(GITHUB_RELEASE_KEY) != GITHUB_RELEASE_VERIFIED_STATUS:
        raise CheckError(f"{GITHUB_RELEASE_KEY} must be {GITHUB_RELEASE_VERIFIED_STATUS}")
    for key, value in approvals.items():
        if value not in ALLOWED_APPROVAL_STATUSES:
            raise CheckError(f"approval {key} has unsupported status: {value}")
        if key in MUST_NOT_BE_APPROVED and value == "approved":
            raise CheckError(f"approval {key} must not be approved")
        if key not in APPROVED_KEYS and value == "approved":
            raise CheckError(f"only {sorted(APPROVED_KEYS)} may be approved")
        if key not in {TAG_CREATION_KEY, GITHUB_RELEASE_KEY} and value in {
            "approved_pending_manual_creation",
            "approved_for_manual_creation",
            TAG_VERIFIED_STATUS,
            GITHUB_RELEASE_VERIFIED_STATUS,
        }:
            raise CheckError("manual operation statuses are only valid for tag/GitHub release gates")
        if key == GITHUB_RELEASE_KEY and value != GITHUB_RELEASE_VERIFIED_STATUS:
            raise CheckError(f"{GITHUB_RELEASE_KEY} must be manually created and verified")

    safety = manifest.get("safety_boundaries")
    if not isinstance(safety, dict) or not safety:
        raise CheckError("safety_boundaries must be a non-empty object")
    for key, value in safety.items():
        if value is not True:
            raise CheckError(f"safety boundary {key} must be true")
    for required_key in [
        "version_switch_performed",
        "release_draft_preparation_approved",
        "tag_created_by_maintainer",
        "automation_tag_creation_disallowed",
        "github_release_creation_approved_for_manual_action",
        "automation_github_release_creation_disallowed",
        "github_release_created_by_maintainer",
        "no_github_release_created_by_automation",
        "no_github_release_modified_by_automation",
        "no_testpypi_upload_performed",
        "no_pypi_publication_performed",
        "no_optional_solver_execution_approved",
    ]:
        if safety.get(required_key) is not True:
            raise CheckError(f"{required_key} must be true")

    evidence = manifest.get("evidence")
    if not isinstance(evidence, dict) or not evidence:
        raise CheckError("evidence must be a non-empty object")
    for key, relative_path in evidence.items():
        if not isinstance(relative_path, str):
            raise CheckError(f"evidence {key} must be a path string")
        path = ROOT / relative_path
        if not path.exists():
            active_report = os.environ.get("OSA_READINESS_SUITE_REPORT")
            active_report_path = (ROOT / active_report).resolve() if active_report else None
            if (
                key == "post_github_release_readiness_suite_json"
                and active_report_path is not None
                and path.resolve() == active_report_path
            ):
                warnings.append(
                    "post-GitHub-release readiness suite report is being generated"
                )
                continue
            raise CheckError(f"evidence file missing for {key}: {relative_path}")

    _assert_approval_records(manifest)
    _assert_operation_records(manifest)
    _assert_manual_operation_packets(manifest)
    _require_text(
        ROOT / "docs" / "versioning_policy.md",
        ["Do not create release tags or GitHub releases from automation in this repo."],
    )

    local_tag_present, tagged_commit = _check_local_git_tag(warnings)
    remote_tag_present, remote_ref, peeled_ref = _check_remote_git_tag(
        warnings=warnings,
        require_remote_tag=require_remote_tag,
    )
    if require_github_release_absent and require_github_release_present:
        raise CheckError("cannot require GitHub release to be both absent and present")
    github_release_absent = False
    github_release_check: str | None = None
    github_release_present = False
    github_release_url: str | None = None
    github_release_prerelease: bool | None = None
    if require_github_release_absent:
        github_release_absent, github_release_check = _check_github_release_absent(
            warnings=warnings,
            require_github_release_absent=require_github_release_absent,
        )
    else:
        (
            github_release_present,
            github_release_check,
            github_release_url,
            github_release_prerelease,
        ) = _check_github_release_present(
            warnings=warnings,
            require_github_release_present=require_github_release_present,
        )

    tag_verification = manifest.get("tag_verification")
    if not isinstance(tag_verification, dict):
        raise CheckError("tag_verification must be an object")
    if tag_verification.get("tag") != EXPECTED_TAG:
        raise CheckError("tag_verification.tag must be v0.9.0rc9")
    if tag_verification.get("local_tag_present") is not True:
        raise CheckError("tag_verification.local_tag_present must be true")
    if tag_verification.get("remote_tag_present") is not True:
        raise CheckError("tag_verification.remote_tag_present must be true")
    if tagged_commit and tag_verification.get("tagged_commit") != tagged_commit:
        raise CheckError("tag_verification.tagged_commit must match local git tag")
    if remote_ref and tag_verification.get("remote_tag_ref") != remote_ref:
        raise CheckError("tag_verification.remote_tag_ref must match remote git tag")

    github_release_verification = manifest.get("github_release_verification")
    if not isinstance(github_release_verification, dict):
        raise CheckError("github_release_verification must be an object")
    if github_release_verification.get("release") != EXPECTED_TAG:
        raise CheckError("github_release_verification.release must be v0.9.0rc9")
    if github_release_verification.get("github_release_present") is not True:
        raise CheckError("github_release_verification.github_release_present must be true")
    if github_release_verification.get("github_release_created_by_maintainer") is not True:
        raise CheckError("github_release_verification.github_release_created_by_maintainer must be true")
    if github_release_verification.get("github_release_prerelease") is not True:
        raise CheckError("github_release_verification.github_release_prerelease must be true")
    if github_release_url and github_release_verification.get("github_release_url") != github_release_url:
        raise CheckError("github_release_verification.github_release_url must match gh release view")

    return {
        "schema_version": manifest["schema_version"],
        "status": "passed",
        "checked_manifest": str(
            manifest_path.relative_to(ROOT) if manifest_path.is_relative_to(ROOT) else manifest_path
        ),
        "manifest_package_version": manifest["package_version"],
        "project_version": project_version,
        "package_version": package_version,
        "version_switch_approved": True,
        "version_switch_performed": True,
        "rc9_release_draft_approved": True,
        "tag_manually_created_and_verified": True,
        "github_release_approved_for_manual_creation": True,
        "github_release_manually_created_and_verified": True,
        "github_release_created_by_maintainer": True,
        "github_release_created_by_automation": False,
        "github_release_created": True,
        "github_release_absent": github_release_absent,
        "github_release_present": github_release_present,
        "github_release_url": github_release_url,
        "github_release_prerelease": github_release_prerelease,
        "github_release_check": github_release_check,
        "local_tag_present": local_tag_present,
        "remote_tag_present": remote_tag_present,
        "remote_tag_ref": remote_ref,
        "remote_peeled_tag_ref": peeled_ref,
        "tagged_commit": tagged_commit,
        "automation_tag_creation_allowed": False,
        "automation_github_release_creation_allowed": False,
        "no_github_release_created_by_automation": True,
        "no_github_release_modified_by_automation": True,
        "no_upload_performed": True,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Approval status manifest path")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument(
        "--require-remote-tag",
        action="store_true",
        help="Fail if the remote v0.9.0rc9 tag cannot be verified",
    )
    parser.add_argument(
        "--require-github-release-absent",
        action="store_true",
        help="Fail if GitHub release absence cannot be verified",
    )
    parser.add_argument(
        "--require-github-release-present",
        action="store_true",
        help="Fail if the GitHub release cannot be verified as present",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path

    try:
        summary = check_manifest(
            manifest_path,
            require_remote_tag=args.require_remote_tag,
            require_github_release_absent=args.require_github_release_absent,
            require_github_release_present=args.require_github_release_present,
        )
    except CheckError as exc:
        print(f"RC9 RELEASE APPROVAL STATUS CHECK FAILED: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2, sort_keys=True))
    if not args.json:
        print("RC9 RELEASE APPROVAL STATUS CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
