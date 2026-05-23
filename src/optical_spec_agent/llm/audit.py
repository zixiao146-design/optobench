"""Audit metadata for opt-in LLM calls."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class LLMCallAuditRecord(BaseModel):
    provider: str
    model: str | None = None
    enabled_requested: bool = False
    environment_gate_enabled: bool = False
    api_key_env_present: bool = False
    called: bool = False
    blocked_reason: str | None = None
    prompt_policy_version: str | None = None
    redacted_prompt_preview: str | None = None
    retrieved_context_sources: list[str] = Field(default_factory=list)
    user_material_details_included: bool = False
    warnings: list[str] = Field(default_factory=list)
    output_status: Literal["not_called", "mocked", "proposed", "failed"] = "not_called"
    network_call_performed: bool = False
