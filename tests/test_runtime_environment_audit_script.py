"""Runtime environment audit script checks."""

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
        [sys.executable, "scripts/audit_runtime_environment.py"],
        cwd=ROOT,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )


def test_runtime_environment_audit_script_runs_and_writes_json(tmp_path):
    result = _run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "RUNTIME ENVIRONMENT AUDIT PASSED" in result.stdout
    assert "NO SOLVER EXECUTION PERFORMED" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout

    report_path = tmp_path / "runtime-environment.json"
    result = _run({"OSA_RUNTIME_ENVIRONMENT_REPORT": str(report_path)})
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert report["project_version"] == "0.9.0rc9.dev0"
    assert report["package_version"] == "0.9.0rc9.dev0"
    assert report["solver_modules_required_for_import"] is False
    assert report["frontend_dependencies_required_for_python_import"] is False
    assert report["solver_execution_performed"] is False


def test_runtime_environment_audit_script_has_no_publish_release_or_solver_opt_in():
    text = (ROOT / "scripts" / "audit_runtime_environment.py").read_text(encoding="utf-8")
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

