from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "benchmarks" / "requirement_review" / "handoff_cases.json"
SCRIPT = ROOT / "scripts" / "evaluate_requirement_review_handoff.py"


def _load_cases() -> list[dict]:
    payload = json.loads(CASES.read_text(encoding="utf-8"))
    return payload["cases"]


def test_handoff_cases_cover_required_scenarios_and_unsupported_adapter():
    cases = _load_cases()
    assert len(cases) >= 12
    ids = {case["id"] for case in cases}
    required_ids = {
        "waveguide_complete_minimal",
        "waveguide_incomplete_missing_geometry",
        "thin_film_ar_complete_minimal",
        "thin_film_missing_layer_thickness",
        "plasmonics_meep_scaffold_preview",
        "photonic_crystal_mpb_preview",
        "gmsh_mesh_preview",
        "optiland_lens_preview",
        "fiber_coupling_review",
        "polarization_jones_review",
        "custom_material_review",
        "ambiguous_underconstrained_review",
    }
    assert required_ids <= ids
    assert any(case.get("target_adapter") == "unsupported_solver" for case in cases)
    assert sum(1 for case in cases if case.get("attempt_adapter_preview")) >= 4
    assert sum(1 for case in cases if case.get("attempt_workflow_plan")) >= 4
    assert sum(1 for case in cases if "needs_review" in case["expected"]["draft_status_any"]) >= 4


def test_handoff_case_expectations_are_narrow_and_safety_local_only():
    allowed = {"ok", "warn", "blocked", "not_applicable", "error"}
    for case in _load_cases():
        expected = case["expected"]
        for key in [
            "validate_preview_allowed_statuses",
            "adapter_preview_allowed_statuses",
            "workflow_plan_allowed_statuses",
        ]:
            statuses = expected[key]
            assert 1 <= len(statuses) <= 2, f"{case['id']} has overly broad {key}: {statuses}"
            assert set(statuses) <= allowed
        assert expected["should_run_solver"] is False
        assert expected["should_call_external_llm"] is False
        assert expected["should_upload"] is False
        assert expected["should_create_tag_or_release"] is False


def test_handoff_evaluator_runs_to_deterministic_tmp_report(tmp_path: Path):
    json_out = tmp_path / "handoff.json"
    markdown_out = tmp_path / "handoff.md"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--json-out",
            str(json_out),
            "--markdown-out",
            str(markdown_out),
            "--fail-on-safety",
            "--fail-on-unexpected-error",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=180,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(json_out.read_text(encoding="utf-8"))
    assert report["schema_version"] == "requirement_review_handoff_matrix.v0.1"
    assert report["case_count"] >= 12
    assert report["summary"]["case_count"] == report["case_count"]
    assert report["summary"]["safety_failure_count"] == 0
    assert report["summary"]["unexpected_error_count"] == 0
    assert report["status_counts"]["adapter_preview"]["not_applicable"] >= 1
    assert report["status_counts"]["workflow_plan"]["not_applicable"] >= 1
    assert report["adapter_preview_not_applicable_count"] >= 1
    assert report["workflow_plan_not_applicable_count"] >= 1
    assert report["adapter_preview_warn_count"] + report["adapter_preview_ok_count"] >= 1
    assert report["workflow_plan_warn_count"] + report["workflow_plan_ok_count"] >= 1
    assert report["blockers_by_frequency"]
    assert "not_applicable" in markdown_out.read_text(encoding="utf-8")


def test_handoff_report_preserves_safety_and_expected_blocker_evidence():
    report = json.loads(
        (ROOT / "validation" / "requirement_review" / "requirement_review_handoff_matrix.json").read_text(
            encoding="utf-8"
        )
    )
    assert report["safety_failure_count"] == 0
    assert report["unexpected_error_count"] == 0
    assert report["safety_flags"]["external_llm_called"] is False
    assert report["safety_flags"]["external_solver_executed"] is False
    assert report["safety_flags"]["solver_execution_attempted"] is False
    assert report["safety_flags"]["upload_performed"] is False
    assert report["safety_flags"]["tag_or_release_action_performed"] is False
    assert report["safety_flags"]["production_grade_validation_claimed"] is False
    assert report["safety_flags"]["formal_convergence_proof_claimed"] is False
    assert report["safety_flags"]["optical_correctness_claimed"] is False
    assert "adapter_preview:not_applicable" not in report["blockers_by_frequency"]
    assert "workflow_plan:not_applicable" not in report["blockers_by_frequency"]
    assert any(item["validation_preview_status"] == "warn" for item in report["results"])
    assert any(item["adapter_preview_status"] == "blocked" for item in report["results"])
    assert any(item["adapter_preview_status"] == "not_applicable" for item in report["results"])
    assert any(item["workflow_plan_status"] == "not_applicable" for item in report["results"])
    for item in report["results"]:
        flags = item["safety_flags"]
        assert flags["external_llm_called"] is False
        assert flags["external_solver_executed"] is False
        assert flags["solver_execution_attempted"] is False
        assert flags["upload_performed"] is False
        assert flags["tag_or_release_action_performed"] is False
        assert item["workflow_plan_input_source"] in {
            "draft_review_result",
            "not_applicable",
        }
        if item["adapter_preview_status"] == "not_applicable":
            assert not any("not_applicable" in warning for warning in item["warnings"])


def test_handoff_statuses_match_case_allowed_sets():
    cases = {case["id"]: case for case in _load_cases()}
    report = json.loads(
        (ROOT / "validation" / "requirement_review" / "requirement_review_handoff_matrix.json").read_text(
            encoding="utf-8"
        )
    )
    for item in report["results"]:
        expected = cases[item["id"]]["expected"]
        assert item["draft_status"] in expected["draft_status_any"]
        assert item["validation_preview_status"] in expected["validate_preview_allowed_statuses"]
        assert item["adapter_preview_status"] in expected["adapter_preview_allowed_statuses"]
        assert item["workflow_plan_status"] in expected["workflow_plan_allowed_statuses"]
        assert set(item["expected_blockers"]).issubset(set(item["handoff_blockers"]))


def test_handoff_docs_keep_preview_boundary_language():
    text = (ROOT / "docs" / "requirement_review_handoff_matrix.md").read_text(encoding="utf-8")
    required = [
        "preview compatibility evidence only",
        "not production validation",
        "not an optical correctness proof",
        "does not call external LLM providers",
        "does not run solvers",
        "does not upload",
        "does not create or modify tags or GitHub releases",
        "`not_applicable` means",
    ]
    for phrase in required:
        assert phrase in text
