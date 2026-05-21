"""Backend evidence invariant checker tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_backend_evidence_invariant_checker_runs_successfully():
    script = ROOT / "scripts" / "check_backend_evidence_invariants.py"
    assert script.exists()
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "BACKEND EVIDENCE INVARIANTS PASSED" in result.stdout
    assert "NO SOLVER EXECUTION PERFORMED" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout
    assert "NO TAG CREATED" in result.stdout
    assert "NO RELEASE CREATED" in result.stdout


def test_backend_evidence_invariant_checker_json_report(tmp_path):
    report_path = tmp_path / "backend-invariants.json"
    env = {**os.environ, "OSA_BACKEND_INVARIANTS_REPORT": str(report_path)}
    result = subprocess.run(
        [sys.executable, "scripts/check_backend_evidence_invariants.py"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "backend_evidence_invariants.v0.1"
    assert payload["passed"] is True
    assert payload["external_solver_executed"] is False
    assert payload["upload_performed"] is False
    assert payload["tag_created"] is False
    assert payload["release_created"] is False
    assert payload["version_release_state"]["pyproject_version"] == "0.9.0rc9.dev0"
    assert payload["solver_evidence_state"]["closed_for"] == [
        "gmsh",
        "optiland",
        "meep",
        "mpb",
    ]
    assert payload["solver_evidence_state"]["deferred_for"] == ["elmer"]
    assert payload["benchmark_and_fixture_state"]["application_domain_benchmarks"] == {
        "pass": 19,
        "warn": 0,
        "fail": 0,
        "total": 19,
    }


def test_backend_evidence_invariant_checker_has_no_external_action_commands():
    text = (ROOT / "scripts" / "check_backend_evidence_invariants.py").read_text(
        encoding="utf-8"
    )
    forbidden = [
        "subprocess",
        "twine upload",
        "git tag",
        "git push",
        "gh release",
        "OSA_RUN_OPTIONAL",
        "run_optional_solver_micro_benchmarks",
    ]
    for phrase in forbidden:
        assert phrase not in text

