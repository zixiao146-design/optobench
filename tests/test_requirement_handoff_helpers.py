from __future__ import annotations

import json
from pathlib import Path

from optical_spec_agent.requirements import (
    RequirementAnswer,
    RequirementIntakeRequest,
    RequirementReviewRequest,
    build_adapter_preview_request,
    build_validation_preview_input,
    build_workflow_plan_request,
    review_requirement_answers,
    run_requirement_intake,
)


ROOT = Path(__file__).resolve().parents[1]


def _review(case_id: str):
    cases = json.loads(
        (ROOT / "benchmarks" / "requirement_review" / "handoff_cases.json").read_text(
            encoding="utf-8"
        )
    )["cases"]
    case = next(item for item in cases if item["id"] == case_id)
    intake = run_requirement_intake(
        RequirementIntakeRequest(
            text=case["text"],
            use_external_llm=False,
            use_rag=True,
            material_source_mode=case.get("material_source_mode", "builtin"),
            user_materials=case.get("user_materials"),
        )
    )
    return review_requirement_answers(
        RequirementReviewRequest(
            intake_result=intake,
            answers=[RequirementAnswer.model_validate(item) for item in case.get("answers", [])],
            target_adapter=case.get("target_adapter"),
        )
    )


def test_validation_handoff_keeps_incomplete_draft_as_warning():
    review = _review("waveguide_incomplete_missing_geometry")
    status = build_validation_preview_input(review)
    assert status.status == "warn"
    assert "validation_preview:missing_fields" in status.blockers
    assert status.input_summary["draft_status"] == "needs_review"
    assert "geometry_material.geometry_definition" in status.input_summary["missing_fields"]
    assert status.safety_flags["external_solver_executed"] is False


def test_adapter_preview_request_structures_existing_geometry_without_fabrication():
    review = _review("gmsh_mesh_preview")
    request = build_adapter_preview_request(review, "gmsh", attempt=True)
    status = request["status"]
    assert status.status == "ok"
    assert not status.blockers
    assert any("geometry_material.geometry_definition" in item for item in status.input_summary["normalizations"])

    geometry = request["spec"].geometry_material.geometry_definition.value
    assert geometry.description == "core width 700 nm, height 300 nm, cladding box 4 um"
    assert geometry.dimensions["width"] == "700 nm"
    assert geometry.dimensions["height"] == "300 nm"
    assert request["spec"].simulation.mesh_setting.value == "min mesh 30 nm in core, max 200 nm in cladding"
    assert status.safety_flags["solver_execution_attempted"] is False


def test_adapter_preview_request_blocks_unsupported_adapter_without_exception():
    review = _review("unsupported_adapter_blocked")
    request = build_adapter_preview_request(review, "unsupported_solver", attempt=True)
    status = request["status"]
    assert status.status == "blocked"
    assert "adapter_preview:unsupported_adapter" in status.blockers
    assert request["spec"] is None
    assert status.safety_flags["external_solver_executed"] is False


def test_workflow_plan_request_is_transparent_about_missing_fields():
    review = _review("ambiguous_underconstrained_review")
    request = build_workflow_plan_request(review, None, attempt=True)
    status = request["status"]
    assert request["input_source"] == "draft_review_result"
    assert "Missing fields preserved in draft" in request["input_text"]
    assert "geometry_material.geometry_definition" in request["input_text"]
    assert "Plan only a guarded local preview handoff" in request["input_text"]
    assert status.status == "warn"
    assert "workflow_plan:input_has_unanswered_questions" in status.blockers
    assert status.safety_flags["upload_performed"] is False


def test_not_applicable_handoff_paths_are_not_blockers():
    review = _review("thin_film_missing_layer_thickness")
    adapter_request = build_adapter_preview_request(review, None, attempt=False)
    workflow_request = build_workflow_plan_request(review, None, attempt=False)
    assert adapter_request["status"].status == "not_applicable"
    assert adapter_request["status"].blockers == []
    assert workflow_request["status"].status == "not_applicable"
    assert workflow_request["status"].blockers == []
