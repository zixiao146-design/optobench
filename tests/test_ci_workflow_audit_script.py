"""CI workflow audit script checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_audit(env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "scripts/audit_ci_workflows.py"],
        cwd=ROOT,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )


def test_ci_workflow_audit_script_runs_and_writes_json(tmp_path: Path):
    script = ROOT / "scripts" / "audit_ci_workflows.py"
    assert script.exists()
    result = _run_audit()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "CI WORKFLOW AUDIT PASSED" in result.stdout
    assert "NO DEFAULT TESTPYPI/PYPI UPLOAD" in result.stdout
    assert "NO DEFAULT TAG OR RELEASE CREATION" in result.stdout
    assert "NO DEFAULT OPTIONAL SOLVER EXECUTION" in result.stdout

    report_path = tmp_path / "ci-audit.json"
    result = _run_audit({"OSA_CI_WORKFLOW_AUDIT_REPORT": str(report_path)})
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["schema_version"] == "ci_workflow_audit.v0.1"
    assert report["status"] == "passed"
    assert report["workflow_count"] >= 1
    assert "ubuntu-latest" in report["platform_coverage"]
    assert "3.11" in report["python_versions"]
    assert report["automatic_ci_runs_optional_solvers_by_default"] is False


def test_ci_workflow_audit_script_rejects_automatic_upload_fixture(tmp_path: Path):
    workflow_dir = tmp_path / ".github" / "workflows"
    workflow_dir.mkdir(parents=True)
    (workflow_dir / "bad.yml").write_text(
        """
name: Bad CI
on:
  push:
    branches: [main]
jobs:
  bad:
    runs-on: ubuntu-latest
    steps:
      - run: twine upload dist/*
""".strip(),
        encoding="utf-8",
    )
    result = _run_audit({"OSA_CI_WORKFLOW_DIR": str(workflow_dir)})
    assert result.returncode != 0
    assert "automatic workflow contains twine upload" in result.stderr


def test_ci_workflow_audit_script_has_no_side_effect_commands():
    text = (ROOT / "scripts" / "audit_ci_workflows.py").read_text(encoding="utf-8")
    assert "subprocess" not in text
    assert "requests" not in text
    assert "urllib" not in text
    assert "os.system" not in text
    assert "CI WORKFLOW AUDIT PASSED" in text
