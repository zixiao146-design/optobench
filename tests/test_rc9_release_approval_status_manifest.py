"""rc9 release approval status manifest checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "validation" / "rc9_release_approval_status.json"
CHECKER = ROOT / "scripts" / "check_rc9_release_approval_status.py"
DOC = ROOT / "docs" / "rc9_release_approval_status_manifest.md"


def test_rc9_release_approval_status_files_exist():
    assert MANIFEST.exists()
    assert CHECKER.exists()
    assert DOC.exists()


def test_rc9_release_approval_status_manifest_records_release_draft_approval():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert data["schema_version"] == "rc9_release_approval_status.v3"
    assert data["package_version"] == "0.9.0rc9"
    assert data["review_status"] == "release_draft_approved_post_version_switch"

    approvals = data["approvals"]
    assert approvals["rc9_release_draft"] == "approved"
    assert approvals["version_switch_to_0_9_0rc9"] == "approved"
    assert approvals["tag_creation_v0_9_0rc9"] == "not_approved"
    assert approvals["github_release_v0_9_0rc9"] == "not_approved"
    assert approvals["testpypi_upload_0_9_0rc9"] == "not_approved"
    assert approvals["pypi_publication"] == "not_approved"
    assert approvals["v1_0_0_release"] == "not_granted"
    assert approvals["optional_solver_execution"] == "not_approved"
    assert sorted(key for key, value in approvals.items() if value == "approved") == [
        "rc9_release_draft",
        "version_switch_to_0_9_0rc9",
    ]
    assert (
        data["approval_records"]["rc9_release_draft"]
        == "docs/rc9_release_draft_approval_2026-05-22.md"
    )
    assert (
        data["approval_records"]["version_switch_to_0_9_0rc9"]
        == "docs/rc9_version_switch_approval_2026-05-22.md"
    )
    assert all(data["safety_boundaries"].values())


def test_rc9_release_approval_status_checker_passes_with_json_output():
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    summary = json.loads(result.stdout)
    assert summary["status"] == "passed"
    assert summary["schema_version"] == "rc9_release_approval_status.v3"
    assert summary["package_version"] == "0.9.0rc9"
    assert summary["version_switch_approved"] is True
    assert summary["version_switch_performed"] is True
    assert summary["rc9_release_draft_approved"] is True
    assert summary["no_tag_created"] is True
    assert summary["no_upload_performed"] is True


def test_rc9_release_approval_status_doc_keeps_non_approval_boundaries():
    text = DOC.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Release Approval Status Manifest",
        "machine-checkable approval gate",
        "release draft preparation is approved",
        "only `version_switch_to_0_9_0rc9` and `rc9_release_draft` are approved",
        "This manifest records approved rc9 release draft preparation",
        "This manifest does not approve tag creation",
        "This manifest does not approve GitHub release creation",
        "This manifest does not approve TestPyPI upload",
        "This manifest does not approve PyPI publication",
        "This manifest does not approve v1.0.0",
        "future maintainer approval",
        "explicit approval phrase",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "docs/rc9_version_switch_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_verification_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json",
        "current 22-check evidence",
        "historical archived 2026-05-22 run remains 21-check evidence",
    ]:
        assert phrase in text
