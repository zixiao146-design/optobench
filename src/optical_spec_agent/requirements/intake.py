"""Pydantic models for preview requirement intake."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


ConstraintStatus = Literal["confirmed", "inferred", "missing", "ambiguous"]
MaterialSource = Literal["builtin", "user_uploaded", "user_pasted", "unknown"]
MaterialSourceMode = Literal["builtin", "user", "merged"]


class RequirementIntakeRequest(BaseModel):
    """Local preview request for requirement intake.

    The default path is deterministic and local-only. External LLM use is an
    explicit opt-in that still requires environment approval in the service.
    """

    text: str
    language_hint: str | None = None
    material_source_mode: MaterialSourceMode = "builtin"
    use_external_llm: bool = False
    use_rag: bool = True
    application_hint: str | None = None
    user_materials: Any | None = None
    top_k_context: int = Field(5, ge=0, le=20)
    include_user_material_details_for_llm: bool = False
    llm_provider: Literal["env", "mock_openai_compatible"] = "env"


class ExtractedConstraint(BaseModel):
    name: str
    value: str | float | int | None = None
    unit: str | None = None
    status: ConstraintStatus
    provenance: str
    note: str | None = None


class MaterialReference(BaseModel):
    name: str
    source: MaterialSource
    status: ConstraintStatus
    provenance: str
    user_must_verify: bool = True
    note: str | None = None


class RequirementIntakeResult(BaseModel):
    original_text: str
    detected_language: str
    application_domain_candidates: list[str] = Field(default_factory=list)
    extracted_constraints: list[ExtractedConstraint] = Field(default_factory=list)
    material_references: list[MaterialReference] = Field(default_factory=list)
    missing_inputs: list[str] = Field(default_factory=list)
    recommended_questions: list[str] = Field(default_factory=list)
    retrieved_context: list[dict[str, Any]] = Field(default_factory=list)
    llm_used: bool = False
    external_llm_called: bool = False
    prompt_policy_version: str | None = None
    llm_call_audit: dict[str, Any] | None = None
    redacted_prompt_preview: str | None = None
    llm_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    safety_flags: dict[str, bool] = Field(default_factory=dict)
    draft_optical_spec_fields: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.0
