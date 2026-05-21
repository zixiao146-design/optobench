"""v1.0 frozen surface compatibility checker tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_v1_0_frozen_surface_compatibility.py"


def test_v1_0_frozen_surface_compatibility_script_runs_successfully():
    assert SCRIPT.exists()
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "V1 FROZEN SURFACE COMPATIBILITY PASSED" in result.stdout
    assert "NO SOLVER EXECUTION PERFORMED" in result.stdout
    assert "NO EXTERNAL LLM CALLED" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout
    assert "NO TAG CREATED" in result.stdout
    assert "NO RELEASE CREATED" in result.stdout


def test_v1_0_frozen_surface_compatibility_script_json_output(tmp_path: Path):
    report_path = tmp_path / "v1-contract-report.json"
    env = os.environ.copy()
    env["OSA_V1_CONTRACT_COMPAT_REPORT"] = str(report_path)
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
        env=env,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["passed"] is True
    assert report["solver_execution_performed"] is False
    assert report["external_llm_called"] is False
    assert report["upload_performed"] is False
    assert report["tag_created"] is False
    assert report["release_created"] is False
    assert report["manifest"]["frozen_api_endpoint_count"] == 0


def test_v1_0_frozen_surface_compatibility_script_has_no_unsafe_commands():
    source = SCRIPT.read_text(encoding="utf-8")
    for phrase in [
        "twine upload",
        "git tag",
        "gh release",
        "OSA_RUN_OPTIONAL",
    ]:
        assert phrase not in source
