"""API surface classification checker tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_surface_classification_script_runs_successfully():
    script = ROOT / "scripts" / "check_api_surface_classification.py"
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
    assert "API SURFACE CLASSIFICATION PASSED" in result.stdout
    assert "API CHANGE GOVERNANCE CHECKS PASSED" in result.stdout
    assert "API CONTRACT PROMOTION REVIEW PASSED" in result.stdout
    assert "NO SOLVER EXECUTION PERFORMED" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout
    assert "NO TAG CREATED" in result.stdout
    assert "NO RELEASE CREATED" in result.stdout
    manifest_text = (ROOT / "docs" / "public_contract_manifest.json").read_text(
        encoding="utf-8"
    )
    assert "v1_0_frozen_surface_compatibility_doc" in manifest_text
    assert "frozen_surface_compatibility_script" in manifest_text
    assert "promotion_review_result" in manifest_text
    assert "no_new_frozen_promotions" in manifest_text


def test_api_surface_classification_script_has_no_release_or_solver_commands():
    source = (ROOT / "scripts" / "check_api_surface_classification.py").read_text(
        encoding="utf-8"
    )
    forbidden = [
        "twine upload",
        "git tag",
        "gh release",
        "OSA_RUN_OPTIONAL",
        "subprocess.run",
        "os.system",
    ]
    for phrase in forbidden:
        assert phrase not in source
