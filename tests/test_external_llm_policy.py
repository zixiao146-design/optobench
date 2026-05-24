from pathlib import Path

from optical_spec_agent.llm.prompting import LLMPromptContext, build_requirement_intake_prompt_bundle
from optical_spec_agent.llm.providers import (
    ExternalLLMConfig,
    MockOpenAICompatibleProvider,
    OpenAICompatibleProvider,
    list_external_llm_provider_metadata,
)
from optical_spec_agent.llm.redaction import redact_secrets
from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake


ROOT = Path(__file__).resolve().parents[1]


def test_redaction_removes_secret_values_but_keeps_env_names():
    secret_prefix = "".join(["s", "k", "-"])
    dashscope_value = f"{secret_prefix}live123456789"
    openai_value = f"{secret_prefix}test987654321"
    bearer_value = "abcDEF1234567890secret"
    text = (
        f"DASHSCOPE_API_KEY={dashscope_value} "
        f"OPENAI_API_KEY={openai_value} Bearer {bearer_value}"
    )

    redacted = redact_secrets(text)

    assert "DASHSCOPE_API_KEY=" in redacted
    assert "OPENAI_API_KEY=" in redacted
    assert dashscope_value not in redacted
    assert openai_value not in redacted
    assert bearer_value not in redacted


def test_prompt_builder_includes_constraints_and_excludes_user_material_details_by_default():
    bundle = build_requirement_intake_prompt_bundle(
        LLMPromptContext(
            original_text="Design a Si waveguide at 1550 nm.",
            detected_language="en",
            deterministic_constraints=[{"name": "wavelength", "value": 1550, "unit": "nm"}],
            material_references=[{"name": "UserSecretGlass", "user_must_verify": True}],
            retrieved_context=[{"source_id": "material:si", "title": "Silicon", "snippet": "waveguide"}],
            missing_inputs=["output_observable_or_monitor"],
            recommended_questions=["Which monitor should be reported?"],
            safety_flags={"external_solver_executed": False},
            user_material_details=[{"name": "UserSecretGlass", "n": 1.7, "user_must_verify": True}],
        )
    )

    assert "wavelength" in bundle.user_prompt
    assert "material:si" in bundle.included_context_sources
    assert "user_material_details" in bundle.excluded_fields
    assert "User material details: excluded by default." in bundle.user_prompt
    assert "n': 1.7" not in bundle.user_prompt


def test_prompt_builder_includes_user_material_details_only_when_requested():
    bundle = build_requirement_intake_prompt_bundle(
        LLMPromptContext(
            original_text="Use user material.",
            detected_language="en",
            include_user_material_details=True,
            user_material_details=[{"name": "UserGlass", "n": 1.7, "user_must_verify": True}],
        )
    )

    assert "UserGlass" in bundle.user_prompt
    assert "user_must_verify" in bundle.user_prompt
    assert "user_material_details" not in bundle.excluded_fields


def test_external_llm_default_is_not_called(monkeypatch):
    monkeypatch.delenv("OSA_ENABLE_EXTERNAL_LLM", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.")
    )

    assert result.external_llm_called is False
    assert result.safety_flags["external_llm_called"] is False
    assert result.llm_call_audit["blocked_reason"] == "not_requested"


def test_use_external_llm_without_env_returns_warning(monkeypatch):
    monkeypatch.delenv("OSA_ENABLE_EXTERNAL_LLM", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.", use_external_llm=True)
    )

    assert result.external_llm_called is False
    assert result.llm_call_audit["blocked_reason"] == "environment_gate_disabled"
    assert any("OSA_ENABLE_EXTERNAL_LLM=1" in item for item in result.recommended_questions)


def test_external_llm_enabled_without_api_key_does_not_call(monkeypatch):
    monkeypatch.setenv("OSA_ENABLE_EXTERNAL_LLM", "1")
    monkeypatch.setenv("OSA_LLM_PROVIDER", "qwen_dashscope")
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.", use_external_llm=True)
    )

    assert result.external_llm_called is False
    assert result.llm_call_audit["blocked_reason"] == "api_key_env_missing"
    assert any("DASHSCOPE_API_KEY" in item for item in result.recommended_questions)


def test_mock_provider_with_env_gate_returns_proposed_suggestions(monkeypatch):
    monkeypatch.setenv("OSA_ENABLE_EXTERNAL_LLM", "1")

    result = run_requirement_intake(
        RequirementIntakeRequest(
            text="Design a Si waveguide at 1550 nm.",
            use_external_llm=True,
            llm_provider="mock_openai_compatible",
        )
    )

    assert result.external_llm_called is True
    assert result.llm_suggestions[0]["status"] == "proposed"
    assert result.llm_suggestions[0]["confirmed"] is False
    assert result.llm_call_audit["output_status"] == "mocked"
    assert result.llm_call_audit["network_call_performed"] is False


def test_openai_compatible_provider_uses_mock_transport_without_leaking_key(monkeypatch):
    monkeypatch.setenv("OSA_ENABLE_EXTERNAL_LLM", "1")
    monkeypatch.setenv("TEST_LLM_KEY", "secret-value")

    provider = OpenAICompatibleProvider(
        ExternalLLMConfig(
            provider="openai_compatible",
            model="mock-model",
            api_key_env="TEST_LLM_KEY",
            enabled=True,
        ),
        transport=lambda prompt, config: {
            "content": "Draft suggestion only.",
            "usage": {"prompt_tokens": 1},
        },
    )

    result = provider.generate("Suggest missing inputs for a waveguide.")

    assert result.called is True
    assert result.content == "Draft suggestion only."
    assert "secret-value" not in result.model_dump_json()


def test_provider_metadata_never_returns_key_values(monkeypatch):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "sk-real-secret-value")
    metadata = list_external_llm_provider_metadata()
    dumped = str(metadata)

    assert "qwen_dashscope" in dumped
    assert "mock_openai_compatible" in dumped
    assert "DASHSCOPE_API_KEY" in dumped
    assert "sk-real-secret-value" not in dumped


def test_phase3b_live_smoke_gate_is_manual_only_documented():
    policy = (ROOT / "docs" / "external_llm_policy.md").read_text(encoding="utf-8")
    provider = (ROOT / "docs" / "qwen_dashscope_provider.md").read_text(encoding="utf-8")
    gate = (ROOT / "docs" / "qwen_live_smoke_gate.md").read_text(encoding="utf-8")

    combined = "\n".join([policy, provider, gate])
    assert "manual-only Qwen/DashScope live-smoke gate" in combined
    assert "The live smoke is not approved by default" in combined
    assert "Codex / automation must not run it" in combined
    assert "readiness suite must not call Qwen/DashScope" in combined
    assert "provider connectivity / response-format" in combined
    assert "not optical correctness" in combined
