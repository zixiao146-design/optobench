"""Packaging metadata audit script checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run(env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "scripts/audit_packaging_metadata.py"],
        cwd=ROOT,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )


def test_packaging_metadata_audit_script_runs_successfully(tmp_path):
    result = _run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PACKAGING METADATA AUDIT PASSED" in result.stdout
    assert "NO SOLVER DEPENDENCY REQUIRED BY DEFAULT" in result.stdout
    assert "NO FRONTEND DEPENDENCY REQUIRED BY DEFAULT" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout

    report_path = tmp_path / "packaging-metadata.json"
    result = _run({"OSA_PACKAGING_METADATA_REPORT": str(report_path)})
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert report["project_version"] == "0.9.0rc9.dev0"
    assert report["forbidden_solver_default_dependencies_found"] == []
    assert report["forbidden_frontend_default_dependencies_found"] == []
    assert report["default_external_solver_required"] is False
    assert report["default_frontend_dependency_required"] is False


def test_packaging_metadata_audit_script_has_no_publish_or_release_commands():
    text = (ROOT / "scripts" / "audit_packaging_metadata.py").read_text(encoding="utf-8")
    forbidden = [
        "twine upload",
        "python -m twine upload",
        "gh release create",
        "git push",
        "git tag",
        "OSA_RUN_OPTIONAL_",
    ]
    for phrase in forbidden:
        assert phrase not in text

