"""Models for requirement-answer review and draft OpticalSpec export."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from optical_spec_agent.requirements.intake import RequirementIntakeResult


AnswerStatus = Literal["user_confirmed", "user_provided", "skipped", "unknown"]


class RequirementAnswer(BaseModel):
    """A user answer to one missing-input or recommended-question prompt."""

    question_id: str
    field_name: str
    value: str | float | int | bool | list[Any] | dict[str, Any] | None = None
    unit: str | None = None
    status: AnswerStatus = "user_provided"
    provenance: str = "user_answer"
    note: str | None = None


class RequirementReviewRequest(BaseModel):
    """Review request that merges intake output with user-provided answers."""

    intake_result: RequirementIntakeResult | dict[str, Any]
    answers: list[RequirementAnswer] = Field(default_factory=list)
    target_adapter: str | None = None
    draft_id: str | None = None
    include_unanswered: bool = True


class RequirementReviewResult(BaseModel):
    """Review result containing a draft/review-only OpticalSpec export."""

    draft_id: str
    merged_constraints: list[dict[str, Any]] = Field(default_factory=list)
    unanswered_questions: list[dict[str, Any]] = Field(default_factory=list)
    applied_answers: list[dict[str, Any]] = Field(default_factory=list)
    unmapped_answers: list[dict[str, Any]] = Field(default_factory=list)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    draft_optical_spec: dict[str, Any] = Field(default_factory=dict)
    draft_status: str = "needs_review"
    validation_preview: dict[str, Any] = Field(default_factory=dict)
    handoff_readiness: dict[str, Any] = Field(default_factory=dict)
    safety_flags: dict[str, bool] = Field(default_factory=dict)
    provenance_summary: dict[str, Any] = Field(default_factory=dict)
    recommended_next_actions: list[str] = Field(default_factory=list)
