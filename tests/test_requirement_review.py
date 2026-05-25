from optical_spec_agent.requirements import (
    RequirementAnswer,
    RequirementIntakeRequest,
    RequirementReviewRequest,
    review_requirement_answers,
    run_requirement_intake,
)


def _intake(text: str = "Design a Si waveguide at 1550 nm with SiO2 cladding."):
    return run_requirement_intake(RequirementIntakeRequest(text=text))


def test_requirement_review_merges_user_answers_without_faking_missing_fields():
    result = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=_intake(),
            answers=[
                RequirementAnswer(
                    question_id="missing:geometry_or_dimensions",
                    field_name="geometry_or_dimensions",
                    value="core width 500 nm, height 220 nm",
                    status="user_provided",
                )
            ],
        )
    )

    assert result.draft_status == "needs_review"
    assert result.safety_flags["external_solver_executed"] is False
    assert result.safety_flags["upload_performed"] is False
    assert result.safety_flags["tag_or_release_action_performed"] is False
    assert result.validation_preview["production_ready"] is False
    assert result.validation_preview["solver_ready"] is False
    assert result.validation_preview["missing_fields"]
    geometry = result.draft_optical_spec["geometry_material"]["geometry_definition"]
    assert geometry["value"] == "core width 500 nm, height 220 nm"
    assert geometry["status"] == "user_provided"
    assert result.draft_optical_spec["simulation"]["monitor_setting"]["status"] == "missing"
    readiness = result.handoff_readiness
    assert set(readiness) >= {"validate_preview", "adapter_preview", "workflow_plan", "safety_flags"}
    assert readiness["adapter_preview"]["status"] == "not_applicable"
    assert readiness["workflow_plan"]["workflow_plan_input_source"] == "draft_review_result"
    assert readiness["safety_flags"]["external_solver_executed"] is False
    assert readiness["safety_flags"]["new_external_llm_call_performed"] is False


def test_requirement_review_preserves_unmapped_answers_outside_optical_spec():
    result = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=_intake(),
            answers=[
                RequirementAnswer(
                    question_id="q-freeform",
                    field_name="freeform_review_note",
                    value="Prefer a compact local preview.",
                    status="user_provided",
                )
            ],
        )
    )

    assert result.unmapped_answers
    assert result.unmapped_answers[0]["field_name"] == "freeform_review_note"
    assert "freeform_review_note" not in result.draft_optical_spec
    assert any("Unmapped answer" in warning for warning in result.validation_preview["warnings"])


def test_requirement_review_conflict_preserves_both_values_and_marks_ambiguous():
    result = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=_intake(),
            answers=[
                RequirementAnswer(
                    question_id="missing:wavelength_range",
                    field_name="wavelength",
                    value=1310,
                    unit="nm",
                    status="user_confirmed",
                )
            ],
        )
    )

    assert result.conflicts
    conflict = result.conflicts[0]
    assert conflict["field"] == "simulation.source_setting"
    assert conflict["resolution"] == "preserve_both_values; mark_field_ambiguous_needs_review; no_override_policy_enabled"
    source_setting = result.draft_optical_spec["simulation"]["source_setting"]
    assert source_setting["status"] == "ambiguous"
    assert source_setting["value"]["deterministic_value"]["wavelength"] == 1550
    assert source_setting["value"]["user_value"] == {"value": 1310, "unit": "nm"}


def test_requirement_review_exports_provenance_for_all_review_sources():
    intake = _intake()
    intake.llm_suggestions = [
        {"field": "geometry", "status": "proposed", "confirmed": False, "source": "external_llm_mock"}
    ]
    result = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=intake,
            answers=[
                RequirementAnswer(
                    question_id="missing:material_system",
                    field_name="material_system",
                    value={"materials": [{"name": "UserGlassX", "user_must_verify": True}]},
                    status="user_provided",
                )
            ],
        )
    )

    provenance = result.draft_optical_spec["_draft_metadata"]["provenance"]
    assert any(key.startswith("deterministic") for key in provenance)
    assert "user_answer" in provenance
    assert "local_rag" in provenance
    assert "llm_proposed" in provenance
    assert result.provenance_summary["llm_suggestions_confirmed"] is False
    material_system = result.draft_optical_spec["geometry_material"]["material_system"]
    assert material_system["status"] in {"ambiguous", "user_provided"}


def test_requirement_review_is_deterministic_for_same_intake_and_answers():
    request = RequirementReviewRequest(
        intake_result=_intake(),
        answers=[
            RequirementAnswer(
                question_id="missing:geometry_or_dimensions",
                field_name="geometry_or_dimensions",
                value="core width 500 nm",
                status="user_provided",
            )
        ],
    )

    first = review_requirement_answers(request)
    second = review_requirement_answers(request)
    assert first.draft_id == second.draft_id
