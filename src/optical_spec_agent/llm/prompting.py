"""Prompt assembly for opt-in requirement-intake LLM suggestions."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from optical_spec_agent.llm.redaction import redacted_preview, redact_secrets


PROMPT_POLICY_VERSION = "requirement_intake_llm_prompt.v0.1"


class LLMPromptContext(BaseModel):
    original_text: str
    detected_language: str
    deterministic_constraints: list[dict[str, Any]] = Field(default_factory=list)
    material_references: list[dict[str, Any]] = Field(default_factory=list)
    retrieved_context: list[dict[str, Any]] = Field(default_factory=list)
    missing_inputs: list[str] = Field(default_factory=list)
    recommended_questions: list[str] = Field(default_factory=list)
    safety_flags: dict[str, bool] = Field(default_factory=dict)
    include_user_material_details: bool = False
    user_material_details: list[dict[str, Any]] = Field(default_factory=list)


class LLMPromptBundle(BaseModel):
    system_prompt: str
    user_prompt: str
    redacted_user_prompt: str
    redacted_prompt_preview: str
    included_context_sources: list[str] = Field(default_factory=list)
    excluded_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    prompt_policy_version: str = PROMPT_POLICY_VERSION


def build_requirement_intake_prompt_bundle(context: LLMPromptContext) -> LLMPromptBundle:
    """Build a redacted, auditable prompt bundle without performing any LLM call."""

    system_prompt = "\n".join(
        [
            "You are helping draft optical requirement fields.",
            "Return suggestions only.",
            "Do not claim physical correctness.",
            "Do not mark uncertain fields as confirmed.",
            "Respect missing and ambiguous status.",
            "Do not treat local RAG retrieval as a correctness proof.",
            "Do not claim production-grade validation or formal convergence proof.",
        ]
    )

    included_sources = [
        str(item.get("source_id"))
        for item in context.retrieved_context
        if item.get("source_id")
    ]
    excluded_fields: list[str] = []
    warnings: list[str] = []
    user_material_section = "User material details: excluded by default."
    if context.include_user_material_details:
        user_material_section = (
            "User material details, all user_must_verify=true: "
            f"{context.user_material_details}"
        )
        if context.user_material_details:
            warnings.append("User material details were explicitly included and remain user_must_verify=true.")
    else:
        excluded_fields.append("user_material_details")

    user_prompt = "\n".join(
        [
            f"Original requirement: {context.original_text}",
            f"Detected language: {context.detected_language}",
            f"Deterministic extracted constraints: {context.deterministic_constraints}",
            f"Material references: {context.material_references}",
            f"Selected local RAG snippets: {context.retrieved_context}",
            f"Missing inputs: {context.missing_inputs}",
            f"Recommended questions: {context.recommended_questions}",
            user_material_section,
            f"Safety flags: {context.safety_flags}",
            "Return draft/proposed suggestions only. Do not overwrite deterministic fields.",
        ]
    )
    redacted_user_prompt = redact_secrets(user_prompt)
    return LLMPromptBundle(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        redacted_user_prompt=redacted_user_prompt,
        redacted_prompt_preview=redacted_preview(redacted_user_prompt),
        included_context_sources=included_sources,
        excluded_fields=excluded_fields,
        warnings=warnings,
    )
