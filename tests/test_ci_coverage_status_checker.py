"""CI coverage status checker tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_checker(env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "scripts/check_ci_coverage_status.py"],
        cwd=ROOT,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )


def test_ci_coverage_status_checker_runs_and_writes_json(tmp_path: Path):
    script = ROOT / "scripts" / "check_ci_coverage_status.py"
    assert script.exists()
    result = _run_checker()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "CI COVERAGE STATUS CHECK PASSED" in result.stdout
    assert "AUTOMATIC CI: ubuntu-latest / Python 3.11" in result.stdout
    assert "WINDOWS COVERAGE: deferred / not currently covered" in result.stdout
    assert "OPTIONAL SOLVER CI: not enabled" in result.stdout
    assert "NO DEFAULT TESTPYPI/PYPI UPLOAD" in result.stdout
    assert "NO DEFAULT TAG OR RELEASE CREATION" in result.stdout
    assert "NO DEFAULT OPTIONAL SOLVER EXECUTION" in result.stdout

    report_path = tmp_path / "ci-coverage-status.json"
    result = _run_checker({"OSA_CI_COVERAGE_STATUS_REPORT": str(report_path)})
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["schema_version"] == "ci_coverage_status_check.v0.1"
    assert report["status"] == "passed"
    assert "ubuntu-latest" in report["workflow_platform_coverage"]
    assert "3.11" in report["workflow_python_versions"]


def test_ci_coverage_status_checker_has_no_side_effect_commands():
    text = (ROOT / "scripts" / "check_ci_coverage_status.py").read_text(encoding="utf-8")
    forbidden = [
        "twine upload",
        "gh release create",
        "git tag",
        "git push",
        "OSA_RUN_OPTIONAL_",
        "requests",
        "urllib",
        "subprocess",
        "os.system",
    ]
    for phrase in forbidden:
        assert phrase not in text
    assert "CI COVERAGE STATUS CHECK PASSED" in text
