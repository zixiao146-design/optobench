from optical_spec_agent.llm.providers import ExternalLLMConfig, OpenAICompatibleProvider
from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake


def test_external_llm_default_is_not_called(monkeypatch):
    monkeypatch.delenv("OSA_ENABLE_EXTERNAL_LLM", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.")
    )

    assert result.external_llm_called is False
    assert result.safety_flags["external_llm_called"] is False


def test_use_external_llm_without_env_returns_warning(monkeypatch):
    monkeypatch.delenv("OSA_ENABLE_EXTERNAL_LLM", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.", use_external_llm=True)
    )

    assert result.external_llm_called is False
    assert any("OSA_ENABLE_EXTERNAL_LLM=1" in item for item in result.recommended_questions)


def test_external_llm_enabled_without_api_key_does_not_call(monkeypatch):
    monkeypatch.setenv("OSA_ENABLE_EXTERNAL_LLM", "1")
    monkeypatch.setenv("OSA_LLM_PROVIDER", "qwen_dashscope")
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    result = run_requirement_intake(
        RequirementIntakeRequest(text="Design a Si waveguide at 1550 nm.", use_external_llm=True)
    )

    assert result.external_llm_called is False
    assert any("DASHSCOPE_API_KEY" in item for item in result.recommended_questions)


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
