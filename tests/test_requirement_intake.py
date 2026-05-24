from optical_spec_agent.llm.providers import ExternalLLMResult
from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake


def test_requirement_intake_extracts_english_constraints_without_llm():
    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="Design a silicon waveguide at 1550 nm with SiO2 cladding using FDTD.",
        )
    )

    assert result.detected_language == "en"
    assert result.external_llm_called is False
    assert result.safety_flags["external_solver_executed"] is False
    assert result.safety_flags["upload_performed"] is False
    assert result.llm_call_audit["blocked_reason"] == "not_requested"
    assert any(item.name == "wavelength" and item.value == 1550 for item in result.extracted_constraints)
    assert any(item.name == "solver_hint" and item.value == "meep" for item in result.extracted_constraints)
    material_names = {item.name for item in result.material_references}
    assert {"Si", "SiO2"} & material_names
    assert "waveguide" in result.application_domain_candidates
    assert result.draft_optical_spec_fields["draft_status"] == "proposed"


def test_requirement_intake_extracts_chinese_constraints_without_llm():
    result = run_requirement_intake(
        RequirementIntakeRequest(text="用 Meep FDTD 仿真二氧化硅薄膜在 532 纳米的反射。")
    )

    assert result.detected_language == "zh-CN"
    assert result.external_llm_called is False
    assert any(item.name == "wavelength" and item.value == 532 for item in result.extracted_constraints)
    assert any(item.name == "solver_hint" and item.value == "meep" for item in result.extracted_constraints)
    assert any(item.status == "confirmed" for item in result.material_references)


def test_requirement_intake_missing_inputs_produce_questions():
    result = run_requirement_intake(RequirementIntakeRequest(text="I need an optical simulation."))

    assert "wavelength_range" in result.missing_inputs
    assert "material_system" in result.missing_inputs
    assert "solver_or_method" in result.missing_inputs
    assert result.recommended_questions
    assert result.external_llm_called is False


def test_requirement_intake_short_material_symbols_do_not_overmatch_unrelated_words():
    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="An agile automatic monitor situation needs editorial notes, not material selection.",
        )
    )

    material_names = {item.name.lower() for item in result.material_references if item.status == "confirmed"}
    assert "si" not in material_names
    assert "ag" not in material_names
    assert "au" not in material_names
    assert "ito" not in material_names
    assert result.external_llm_called is False


def test_requirement_intake_recognizes_bilingual_material_aliases_without_llm():
    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="用氮化硅波导和熔融石英包层在1550nm工作，并检查氧化铝、氧化铟锡和砷化镓别名。",
        )
    )

    material_names = {item.name.lower() for item in result.material_references}
    assert "si3n4" in material_names
    assert "sio2" in material_names
    assert "al2o3" in material_names
    assert "ito" in material_names
    assert "gaas" in material_names
    assert result.external_llm_called is False


def test_requirement_intake_maps_solver_hints_deterministically():
    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="Use finite element FEM, mesh 网格, ray tracing 光线追迹, MPB 能带, and FDTD 时域有限差分 hints.",
        )
    )

    solvers = {
        item.value
        for item in result.extracted_constraints
        if item.name == "solver_hint" and item.value is not None
    }
    assert {"elmer", "gmsh", "optiland", "mpb", "meep"} <= solvers
    assert result.external_llm_called is False


def test_requirement_intake_custom_material_mentions_remain_user_verified_unknown_source():
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Use a pasted material called CustomGlass n=1.52 k=0.0 for a 550 nm lens preview.")
    )

    custom = next(item for item in result.material_references if item.name == "CustomGlass")
    assert custom.source == "unknown"
    assert custom.user_must_verify is True
    assert "Builtin" not in (custom.note or "")
    assert result.external_llm_called is False


def test_requirement_intake_mock_provider_can_return_draft_suggestions():
    class MockProvider:
        def generate(self, prompt: str) -> ExternalLLMResult:
            assert "Do not mark uncertain fields as confirmed" in prompt
            return ExternalLLMResult(
                provider="mock",
                model="mock-model",
                called=True,
                content="Draft suggestion: ask for waveguide width.",
            )

    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="Design a Si waveguide at 1550 nm.",
            use_external_llm=True,
        ),
        llm_provider=MockProvider(),
    )

    assert result.external_llm_called is True
    assert result.llm_used is True
    assert result.llm_suggestions[0]["status"] == "proposed"
    assert result.llm_suggestions[0]["confirmed"] is False
    assert "Draft suggestion" in result.llm_suggestions[0]["content"]


def test_requirement_intake_records_llm_conflict_without_overwriting_deterministic_constraint():
    class ConflictingProvider:
        config = type("Config", (), {"api_key_env": None})()

        def generate(self, prompt: str) -> ExternalLLMResult:
            return ExternalLLMResult(
                provider="mock",
                model="mock-model",
                called=True,
                content="Proposed wavelength: 1310 nm.",
            )

    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="Design a Si waveguide at 1550 nm.",
            use_external_llm=True,
        ),
        llm_provider=ConflictingProvider(),
    )

    assert any(item.name == "wavelength" and item.value == 1550 for item in result.extracted_constraints)
    assert result.conflicts
    assert result.conflicts[0]["field"] == "wavelength"
    assert result.conflicts[0]["resolution"] == "keep_deterministic_constraint; review_llm_suggestion"
