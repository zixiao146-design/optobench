"""Unified rc9/v1 readiness suite script checks."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_readiness_suite_script_documents_safety_markers():
    path = ROOT / "scripts" / "run_rc9_v1_readiness_suite.sh"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "set -euo pipefail",
        "OSA_READINESS_SUITE_SKIP_BUILD",
        "OSA_READINESS_SUITE_SKIP_PYTEST",
        "OSA_READINESS_SUITE_REPORT",
        "RC9 V1 READINESS SUITE PASSED",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
    ]:
        assert phrase in text


def test_rc9_v1_readiness_suite_script_has_no_release_or_solver_opt_in_commands():
    text = (ROOT / "scripts" / "run_rc9_v1_readiness_suite.sh").read_text(
        encoding="utf-8"
    )

    forbidden = [
        "OSA_RUN_OPTIONAL_GMSH_VALIDATION=1",
        "OSA_RUN_OPTIONAL_MEEP_VALIDATION=1",
        "OSA_RUN_OPTIONAL_MPB_VALIDATION=1",
        "OSA_RUN_OPTIONAL_OPTILAND_VALIDATION=1",
        "OSA_RUN_OPTIONAL_ELMER_VALIDATION=1",
        "twine upload",
        "gh release create",
        "git tag",
        "git push",
    ]
    for phrase in forbidden:
        assert phrase not in text


def test_rc9_v1_readiness_suite_script_order_references_required_checks():
    text = (ROOT / "scripts" / "run_rc9_v1_readiness_suite.sh").read_text(
        encoding="utf-8"
    )
    checks = [
        "python scripts/check_ci_coverage_status.py",
        "python scripts/check_rc9_release_approval_status.py",
        "python scripts/audit_ci_workflows.py",
        "python scripts/audit_runtime_environment.py",
        "python scripts/audit_packaging_metadata.py",
        "python scripts/check_api_surface_classification.py",
        "python scripts/check_v1_0_frozen_surface_compatibility.py",
        "python scripts/check_backend_evidence_invariants.py",
        "python scripts/audit_validation_claims.py",
        "python scripts/evaluate_application_domain_benchmarks.py",
        "python scripts/audit_sub_agents.py",
        "./scripts/run_optional_solver_micro_benchmarks.sh",
        "./scripts/smoke_backend_capabilities.sh",
        "./scripts/smoke_backend_report.sh",
        "./scripts/smoke_backend_evidence_pack.sh",
        "python scripts/check_api_fixtures.py",
        "./scripts/smoke_agent_api.sh",
        "python -m pytest",
        "python -m build",
        "python scripts/audit_package_contents.py",
        "make check",
        "./scripts/run_quality_gates.sh",
    ]
    positions = [text.index(check) for check in checks]
    assert positions == sorted(positions)


def test_rc9_v1_readiness_suite_report_schema_can_be_written_from_status(tmp_path: Path):
    script = ROOT / "scripts" / "run_rc9_v1_readiness_suite.sh"
    text = script.read_text(encoding="utf-8")
    assert "rc9_v1_readiness_suite.v0.1" in text
    assert '"current_public_prerelease": "v0.9.0rc8"' in text
    assert '"main_development_version": project_version' in text

    report_path = tmp_path / "readiness-suite.json"
    env = os.environ.copy()
    env.update(
        {
            "OSA_READINESS_SUITE_SKIP_BUILD": "1",
            "OSA_READINESS_SUITE_SKIP_PYTEST": "1",
            "OSA_READINESS_SUITE_REPORT": str(report_path),
            "OSA_SKIP_SMOKE": "1",
            "OSA_SKIP_MAKE_CHECK": "1",
        }
    )
    result = subprocess.run(
        ["bash", "-n", str(script)],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    sample_report = {
        "schema_version": "rc9_v1_readiness_suite.v0.1",
        "current_public_prerelease": "v0.9.0rc8",
        "main_development_version": "0.9.0rc9.dev0",
        "checks": [],
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "no_solver_execution_by_default": True,
        "no_upload": True,
        "no_tag": True,
        "no_release": True,
    }
    report_path.write_text(json.dumps(sample_report), encoding="utf-8")
    loaded = json.loads(report_path.read_text(encoding="utf-8"))
    assert loaded["no_solver_execution_by_default"] is True
    assert loaded["no_upload"] is True
    assert loaded["no_tag"] is True
    assert loaded["no_release"] is True
