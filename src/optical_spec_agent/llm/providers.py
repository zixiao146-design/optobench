"""Opt-in external LLM provider abstraction.

The default provider is a no-op. This module does not add an SDK dependency and
does not perform network calls unless a future caller injects a transport and
explicit environment gates are enabled.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Literal, Protocol

from pydantic import BaseModel

from optical_spec_agent.llm.redaction import redacted_preview


class ExternalLLMConfig(BaseModel):
    provider: Literal["none", "openai_compatible", "qwen_dashscope", "mock_openai_compatible"] = "none"
    model: str | None = None
    base_url: str | None = None
    api_key_env: str | None = None
    timeout_s: float = 30
    max_tokens: int = 1024
    enabled: bool = False


class ExternalLLMResult(BaseModel):
    provider: str
    model: str | None = None
    called: bool = False
    content: str | None = None
    usage: dict[str, Any] | None = None
    warnings: list[str] = []
    redacted_prompt_preview: str | None = None
    network_call_performed: bool = False
    output_status: str = "not_called"


class BaseExternalLLMProvider(Protocol):
    config: ExternalLLMConfig

    def generate(self, prompt: str) -> ExternalLLMResult:
        """Generate draft text from a prompt."""


class NoopLLMProvider:
    def __init__(self, config: ExternalLLMConfig | None = None) -> None:
        self.config = config or ExternalLLMConfig()

    def generate(self, prompt: str) -> ExternalLLMResult:
        warnings = ["External LLM is disabled; no provider was called."]
        if os.getenv("OSA_ENABLE_EXTERNAL_LLM") != "1":
            warnings.append("External LLM requested but OSA_ENABLE_EXTERNAL_LLM=1 is not set.")
        return ExternalLLMResult(
            provider=self.config.provider,
            model=self.config.model,
            called=False,
            warnings=warnings,
            redacted_prompt_preview=redacted_preview(prompt),
        )


class MockOpenAICompatibleProvider:
    """Deterministic local provider for tests and preview fixtures.

    This provider never performs network I/O. It still requires the explicit
    external LLM environment gate so tests exercise the same opt-in flow as
    real provider scaffolds.
    """

    def __init__(self, config: ExternalLLMConfig | None = None) -> None:
        self.config = config or ExternalLLMConfig(
            provider="mock_openai_compatible",
            model="mock-qwen-compatible-preview",
            enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
        )

    def generate(self, prompt: str) -> ExternalLLMResult:
        if os.getenv("OSA_ENABLE_EXTERNAL_LLM") != "1" or not self.config.enabled:
            return ExternalLLMResult(
                provider=self.config.provider,
                model=self.config.model,
                called=False,
                warnings=["External LLM requested but OSA_ENABLE_EXTERNAL_LLM=1 is not set."],
                redacted_prompt_preview=redacted_preview(prompt),
                output_status="not_called",
            )
        content = (
            "Proposed suggestion: ask for waveguide width, simulation boundary "
            "conditions, mesh resolution, and output monitors. This is not confirmed."
        )
        return ExternalLLMResult(
            provider=self.config.provider,
            model=self.config.model,
            called=True,
            content=content,
            usage={"mock_tokens": len(prompt.split())},
            warnings=["Mock provider only; no network call was performed."],
            redacted_prompt_preview=redacted_preview(prompt),
            network_call_performed=False,
            output_status="mocked",
        )


class OpenAICompatibleProvider:
    """OpenAI-compatible provider scaffold.

    A callable transport can be injected by tests or future integrations. The
    API key is checked by environment variable name only and is never returned.
    """

    def __init__(
        self,
        config: ExternalLLMConfig,
        transport: Callable[[str, ExternalLLMConfig], dict[str, Any]] | None = None,
    ) -> None:
        self.config = config
        self._transport = transport

    def generate(self, prompt: str) -> ExternalLLMResult:
        warnings = _gate_warnings(self.config)
        if warnings:
            return ExternalLLMResult(
                provider=self.config.provider,
                model=self.config.model,
                called=False,
                warnings=warnings,
                redacted_prompt_preview=redacted_preview(prompt),
            )
        if self._transport is None:
            return ExternalLLMResult(
                provider=self.config.provider,
                model=self.config.model,
                called=False,
                warnings=[
                    "External LLM transport is not configured; no network call was made.",
                ],
                redacted_prompt_preview=redacted_preview(prompt),
            )
        try:
            payload = self._transport(prompt, self.config)
        except Exception as exc:  # noqa: BLE001
            return ExternalLLMResult(
                provider=self.config.provider,
                model=self.config.model,
                called=False,
                warnings=[f"External LLM provider returned an error: {exc}"],
                redacted_prompt_preview=redacted_preview(prompt),
                output_status="failed",
            )
        return ExternalLLMResult(
            provider=self.config.provider,
            model=self.config.model,
            called=True,
            content=payload.get("content"),
            usage=payload.get("usage"),
            warnings=list(payload.get("warnings", [])),
            redacted_prompt_preview=redacted_preview(prompt),
            network_call_performed=True,
            output_status="proposed",
        )


def build_external_llm_config_from_env() -> ExternalLLMConfig:
    provider = os.getenv("OSA_LLM_PROVIDER", "none")
    if provider not in {"none", "openai_compatible", "qwen_dashscope", "mock_openai_compatible"}:
        provider = "none"
    api_key_env = os.getenv("OSA_LLM_API_KEY_ENV")
    if provider == "qwen_dashscope" and not api_key_env:
        api_key_env = "DASHSCOPE_API_KEY"
    return ExternalLLMConfig(
        provider=provider,  # type: ignore[arg-type]
        model=os.getenv("OSA_LLM_MODEL"),
        base_url=os.getenv("OSA_LLM_BASE_URL"),
        api_key_env=api_key_env,
        enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
    )


def build_external_llm_provider_from_env() -> BaseExternalLLMProvider:
    config = build_external_llm_config_from_env()
    if config.provider == "none":
        return NoopLLMProvider(config)
    if config.provider == "mock_openai_compatible":
        return MockOpenAICompatibleProvider(config)
    return OpenAICompatibleProvider(config)


def qwen_dashscope_profile() -> dict[str, Any]:
    return {
        "provider": "qwen_dashscope",
        "profile": "openai_compatible",
        "compatible_mode": "openai_compatible",
        "default": False,
        "called_by_default": False,
        "enabled": os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1"
        and os.getenv("OSA_LLM_PROVIDER") == "qwen_dashscope",
        "configured_model": os.getenv("OSA_LLM_MODEL"),
        "api_key_env_name": "DASHSCOPE_API_KEY",
        "base_url_env_name": "OSA_LLM_BASE_URL",
        "model_env_name": "OSA_LLM_MODEL",
        "warnings": [
            "Qwen/DashScope is an opt-in OpenAI-compatible scaffold.",
            "API key values are never returned.",
        ],
    }


def list_external_llm_provider_metadata() -> list[dict[str, Any]]:
    return [
        {
            "provider": "none",
            "default": True,
            "called_by_default": False,
            "enabled": True,
            "configured_model": None,
            "api_key_env_name": None,
            "base_url_env_name": None,
            "warnings": ["No external LLM call is made."],
        },
        {
            "provider": "openai_compatible",
            "default": False,
            "called_by_default": False,
            "enabled": os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1"
            and os.getenv("OSA_LLM_PROVIDER") == "openai_compatible",
            "configured_model": os.getenv("OSA_LLM_MODEL"),
            "api_key_env_name": os.getenv("OSA_LLM_API_KEY_ENV") or "configured by OSA_LLM_API_KEY_ENV",
            "base_url_env_name": "OSA_LLM_BASE_URL",
            "warnings": [
                "Requires OSA_ENABLE_EXTERNAL_LLM=1, provider config, and API key env.",
                "API key values are never returned.",
            ],
        },
        qwen_dashscope_profile(),
        {
            "provider": "mock_openai_compatible",
            "profile": "openai_compatible",
            "default": False,
            "called_by_default": False,
            "enabled": os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
            "configured_model": "mock-qwen-compatible-preview",
            "api_key_env_name": None,
            "base_url_env_name": None,
            "warnings": [
                "Local deterministic mock provider for tests and preview fixtures.",
                "No network call is performed.",
            ],
        },
    ]


def _gate_warnings(config: ExternalLLMConfig) -> list[str]:
    warnings: list[str] = []
    if not config.enabled or os.getenv("OSA_ENABLE_EXTERNAL_LLM") != "1":
        warnings.append("External LLM requested but OSA_ENABLE_EXTERNAL_LLM=1 is not set.")
    if config.provider == "none":
        warnings.append("External LLM requested but provider is 'none'.")
    if config.provider == "mock_openai_compatible":
        return warnings
    if not config.api_key_env:
        warnings.append("External LLM requested but api_key_env is not configured.")
    elif not os.getenv(config.api_key_env):
        warnings.append(f"External LLM requested but {config.api_key_env} is not set.")
    return warnings
