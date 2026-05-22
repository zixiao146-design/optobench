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


def test_rc9_release_approval_status_manifest_is_pending_and_safe():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert data["schema_version"] == "rc9_release_approval_status.v1"
    assert data["main_development_version"] == "0.9.0rc9.dev0"
    assert data["review_status"] == "pending_maintainer_approval"

    approvals = data["approvals"]
    assert "approved" not in approvals.values()
    assert approvals["rc9_release_draft"] == "not_granted"
    assert approvals["version_switch_to_0_9_0rc9"] == "not_approved"
    assert approvals["tag_creation_v0_9_0rc9"] == "not_approved"
    assert approvals["github_release_v0_9_0rc9"] == "not_approved"
    assert approvals["testpypi_upload_0_9_0rc9"] == "not_approved"
    assert approvals["pypi_publication"] == "not_approved"
    assert approvals["v1_0_0_release"] == "not_granted"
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
    assert summary["main_development_version"] == "0.9.0rc9.dev0"
    assert summary["approvals_pending"] is True
    assert summary["no_version_switch_performed"] is True
    assert summary["no_tag_created"] is True


def test_rc9_release_approval_status_doc_keeps_non_approval_boundaries():
    text = DOC.read_text(encoding="utf-8")
    for phrase in [
        "rc9 Release Approval Status Manifest",
        "machine-checkable approval gate",
        "This manifest does not approve version switch",
        "This manifest does not approve tag creation",
        "This manifest does not approve GitHub release creation",
        "This manifest does not approve TestPyPI upload",
        "This manifest does not approve PyPI publication",
        "This manifest does not approve v1.0.0",
        "future maintainers",
        "explicit approval phrase",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "current 22-check evidence",
        "historical archived 2026-05-22 run remains 21-check evidence",
    ]:
        assert phrase in text
