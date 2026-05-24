"""Helpers for review-only draft OpticalSpec preview handoff diagnostics."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any, Literal

from pydantic import BaseModel, Field

from optical_spec_agent.adapters.registry import AdapterRegistryError, get_adapter
from optical_spec_agent.models.base import (
    GeometryDefinition,
    MaterialEntry,
    MaterialSystem,
    ParticleInfo,
    SourceSetting,
    StatusField,
    SubstrateOrFilmInfo,
    SweepPlan,
)
from optical_spec_agent.models.spec import OpticalSpec
from optical_spec_agent.requirements.review import RequirementReviewResult


HandoffState = Literal["ok", "warn", "blocked", "not_applicable", "error"]
HandoffPath = Literal["validate", "adapter_preview", "workflow_plan"]

SAFETY_FLAGS: dict[str, bool] = {
    "external_solver_executed": False,
    "solver_execution_attempted": False,
    "new_external_llm_call_performed": False,
    "upload_performed": False,
    "tag_or_release_action_performed": False,
    "production_grade_validation_claimed": False,
    "formal_convergence_proof_claimed": False,
    "optical_correctness_claimed": False,
}


class DraftHandoffStatus(BaseModel):
    """Status and diagnostics for one preview handoff path."""

    status: HandoffState
    path: HandoffPath
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    input_summary: dict[str, Any] = Field(default_factory=dict)
    preview_artifact_summary: dict[str, Any] = Field(default_factory=dict)
    safety_flags: dict[str, bool] = Field(default_factory=dict)


def summarize_draft_for_handoff(review_result: RequirementReviewResult) -> dict[str, Any]:
    """Return deterministic, review-only summary data for preview handoff."""

    validation = review_result.validation_preview
    draft = review_result.draft_optical_spec
    fields_present = _draft_fields_present(draft)
    return {
        "draft_id": review_result.draft_id,
        "draft_status": review_result.draft_status,
        "review_only": True,
        "fields_present": fields_present,
        "missing_fields": _string_list(validation.get("missing_fields")),
        "validation_errors": _string_list(validation.get("errors")),
        "validation_warnings": _string_list(validation.get("warnings")),
        "unanswered_question_count": len(review_result.unanswered_questions),
        "conflict_count": len(review_result.conflicts),
        "unmapped_answer_count": len(review_result.unmapped_answers),
        "materials": _material_names(draft),
        "answered_fields": sorted(
            {
                str(item.get("mapped_path") or item.get("field_name"))
                for item in review_result.applied_answers
                if item.get("applied_to_draft_spec")
            }
        ),
    }


def build_validation_preview_input(review_result: RequirementReviewResult) -> DraftHandoffStatus:
    """Classify the existing safe validation preview without revalidating."""

    validation = review_result.validation_preview
    blockers: list[str] = []
    if validation.get("missing_fields"):
        blockers.append("validation_preview:missing_fields")
    if validation.get("errors"):
        blockers.append("validation_preview:errors")
    if review_result.unanswered_questions:
        blockers.append("review:unanswered_questions")
    if review_result.conflicts:
        blockers.append("review:conflicts")
    if review_result.unmapped_answers:
        blockers.append("review:unmapped_answers")

    status: HandoffState = "warn" if blockers or validation.get("warnings") else "ok"
    return DraftHandoffStatus(
        status=status,
        path="validate",
        warnings=_string_list(validation.get("warnings")),
        blockers=blockers,
        input_summary=summarize_draft_for_handoff(review_result),
        preview_artifact_summary={
            "validator": validation.get("validator", "unknown"),
            "schema_validation_passed": bool(validation.get("schema_validation_passed")),
            "production_ready": bool(validation.get("production_ready")),
            "solver_ready": bool(validation.get("solver_ready")),
        },
        safety_flags=_handoff_safety_flags(review_result),
    )


def build_adapter_preview_request(
    review_result: RequirementReviewResult,
    target_adapter: str | None,
    *,
    attempt: bool = True,
) -> dict[str, Any]:
    """Build a scaffold-only adapter preview request from a draft review result."""

    summary = summarize_draft_for_handoff(review_result)
    if not attempt:
        return {
            "spec": None,
            "target_adapter": target_adapter,
            "status": DraftHandoffStatus(
                status="not_applicable",
                path="adapter_preview",
                input_summary={**summary, "attempted": False, "reason": "case marks adapter preview as intentionally not attempted"},
                preview_artifact_summary={"attempted": False},
                safety_flags=_handoff_safety_flags(review_result),
            ),
        }
    if not target_adapter:
        return {
            "spec": None,
            "target_adapter": None,
            "status": DraftHandoffStatus(
                status="not_applicable",
                path="adapter_preview",
                input_summary={**summary, "attempted": False, "reason": "no target_adapter supplied"},
                preview_artifact_summary={"attempted": False},
                safety_flags=_handoff_safety_flags(review_result),
            ),
        }

    try:
        adapter = get_adapter(target_adapter)
    except AdapterRegistryError as exc:
        return {
            "spec": None,
            "target_adapter": target_adapter,
            "status": DraftHandoffStatus(
                status="blocked",
                path="adapter_preview",
                warnings=[str(exc)],
                blockers=["adapter_preview:unsupported_adapter"],
                input_summary={**summary, "attempted": True, "target_adapter": target_adapter},
                preview_artifact_summary={"attempted": True, "error": str(exc)},
                safety_flags=_handoff_safety_flags(review_result),
            ),
        }

    spec = OpticalSpec.model_validate(deepcopy(review_result.draft_optical_spec))
    normalizations = _normalize_preview_spec(spec)
    readiness = adapter.validate_ready(spec)
    missing_required = list(getattr(readiness, "missing_required", []))
    readiness_warnings = list(getattr(readiness, "warnings", []))
    blockers = [f"adapter_preview:missing_required:{item}" for item in missing_required]
    status: HandoffState = "warn" if blockers or readiness_warnings else "ok"
    return {
        "spec": spec,
        "target_adapter": adapter.tool_name,
        "status": DraftHandoffStatus(
            status=status,
            path="adapter_preview",
            warnings=readiness_warnings,
            blockers=blockers,
            input_summary={
                **summary,
                "attempted": True,
                "target_adapter": adapter.tool_name,
                "normalizations": normalizations,
                "note": "Input is derived from draft_review_result; no missing values are fabricated.",
            },
            preview_artifact_summary={
                "attempted": True,
                "tool": adapter.tool_name,
                "preview_only": True,
                "missing_required": missing_required,
                "limitations": list(adapter.limitations),
            },
            safety_flags=_handoff_safety_flags(review_result),
        ),
    }


def build_workflow_plan_request(
    review_result: RequirementReviewResult,
    target_adapter: str | None = None,
    *,
    attempt: bool = True,
) -> dict[str, Any]:
    """Build transparent workflow-plan text from the draft review result."""

    summary = summarize_draft_for_handoff(review_result)
    if not attempt:
        return {
            "input_text": "",
            "target_adapter": target_adapter,
            "input_source": "not_applicable",
            "status": DraftHandoffStatus(
                status="not_applicable",
                path="workflow_plan",
                input_summary={**summary, "attempted": False, "reason": "case marks workflow-plan as intentionally not attempted"},
                preview_artifact_summary={"attempted": False},
                safety_flags=_handoff_safety_flags(review_result),
            ),
        }

    input_text = _workflow_text_from_review(review_result, target_adapter)
    blockers: list[str] = []
    if review_result.unanswered_questions:
        blockers.append("workflow_plan:input_has_unanswered_questions")
    if review_result.conflicts:
        blockers.append("workflow_plan:input_has_conflicts")
    if review_result.unmapped_answers:
        blockers.append("workflow_plan:input_has_unmapped_answers")
    status: HandoffState = "warn" if blockers else "ok"
    return {
        "input_text": input_text,
        "target_adapter": target_adapter or "auto",
        "input_source": "draft_review_result",
        "status": DraftHandoffStatus(
            status=status,
            path="workflow_plan",
            blockers=blockers,
            input_summary={**summary, "attempted": True, "target_adapter": target_adapter or "auto"},
            preview_artifact_summary={
                "attempted": True,
                "input_source": "draft_review_result",
                "input_excerpt": input_text[:320],
            },
            safety_flags=_handoff_safety_flags(review_result),
        ),
    }


def _normalize_preview_spec(spec: OpticalSpec) -> list[str]:
    normalizations: list[str] = []
    geometry = spec.geometry_material.geometry_definition
    if isinstance(geometry, StatusField) and geometry.status != "missing":
        normalized = _coerce_geometry_definition(geometry.value, spec)
        if normalized is not None and normalized != geometry.value:
            geometry.value = normalized
            normalizations.append("geometry_material.geometry_definition structured from existing draft value")

    material_system = spec.geometry_material.material_system
    if isinstance(material_system, StatusField) and material_system.status != "missing":
        normalized_materials = _coerce_material_system(material_system.value)
        if normalized_materials is not None and normalized_materials != material_system.value:
            material_system.value = normalized_materials
            normalizations.append("geometry_material.material_system structured from existing draft value")

    substrate = spec.geometry_material.substrate_or_film_info
    if isinstance(substrate, StatusField) and substrate.status != "missing" and isinstance(substrate.value, dict):
        substrate.value = SubstrateOrFilmInfo.model_validate(substrate.value)
        normalizations.append("geometry_material.substrate_or_film_info structured from existing draft value")

    particle = spec.geometry_material.particle_info
    if isinstance(particle, StatusField) and particle.status != "missing" and isinstance(particle.value, dict):
        particle.value = ParticleInfo.model_validate(particle.value)
        normalizations.append("geometry_material.particle_info structured from existing draft value")

    source = spec.simulation.source_setting
    if isinstance(source, StatusField) and source.status != "missing":
        normalized_source = _coerce_source_setting(source.value)
        if normalized_source is not None and normalized_source != source.value:
            source.value = normalized_source
            normalizations.append("simulation.source_setting structured from existing draft value")

    sweep = spec.simulation.sweep_plan
    if isinstance(sweep, StatusField) and sweep.status != "missing" and isinstance(sweep.value, dict):
        sweep.value = SweepPlan.model_validate(sweep.value)
        normalizations.append("simulation.sweep_plan structured from existing draft value")

    spec.collect_all()
    return normalizations


def _coerce_geometry_definition(value: Any, spec: OpticalSpec) -> GeometryDefinition | None:
    if isinstance(value, GeometryDefinition):
        return value
    if isinstance(value, dict):
        return GeometryDefinition.model_validate(value)
    if isinstance(value, str) and value.strip():
        return GeometryDefinition(
            geometry_type=_infer_geometry_type(spec),
            description=value,
            dimensions=_extract_dimensions(value),
            units=_infer_units(value),
        )
    return None


def _coerce_material_system(value: Any) -> MaterialSystem | None:
    if isinstance(value, MaterialSystem):
        return value
    if not isinstance(value, dict):
        return None
    materials: list[MaterialEntry] = []
    for item in value.get("materials", []):
        if isinstance(item, MaterialEntry):
            materials.append(item)
        elif isinstance(item, dict) and item.get("name"):
            materials.append(
                MaterialEntry(
                    name=str(item.get("name")),
                    role=str(item.get("role") or item.get("source") or ""),
                    notes=str(item.get("note") or item.get("provenance") or ""),
                )
            )
    return MaterialSystem(materials=materials, description=str(value.get("description", "")))


def _coerce_source_setting(value: Any) -> SourceSetting | None:
    if isinstance(value, SourceSetting):
        return value
    if not isinstance(value, dict):
        return None
    payload = dict(value)
    if "wavelength_range" not in payload and payload.get("wavelength") is not None:
        payload["wavelength_range"] = f"{payload['wavelength']} {payload.get('unit', 'nm')}"
    return SourceSetting.model_validate(payload)


def _workflow_text_from_review(review_result: RequirementReviewResult, target_adapter: str | None) -> str:
    summary = summarize_draft_for_handoff(review_result)
    missing_fields = ", ".join(summary["missing_fields"][:14]) or "none recorded"
    fields_present = ", ".join(summary["fields_present"][:14]) or "none recorded"
    answered_fields = ", ".join(summary["answered_fields"][:14]) or "none recorded"
    materials = ", ".join(summary["materials"][:12]) or "none recorded"
    conflicts = ", ".join(item.get("field", "unknown") for item in review_result.conflicts) or "none recorded"
    unmapped = ", ".join(item.get("field_name", "unknown") for item in review_result.unmapped_answers) or "none recorded"
    return (
        "Workflow-plan input source: draft_review_result.\n"
        f"Draft id: {review_result.draft_id}. Draft status: {review_result.draft_status}. Target adapter: {target_adapter or 'auto'}.\n"
        f"Present draft fields: {fields_present}.\n"
        f"Answered fields: {answered_fields}.\n"
        f"Materials in draft: {materials}.\n"
        f"Missing fields preserved in draft: {missing_fields}.\n"
        f"Conflicts preserved in draft: {conflicts}.\n"
        f"Unmapped answers preserved in review metadata: {unmapped}.\n"
        "Plan only a guarded local preview handoff. Do not run solvers."
    )


def _infer_geometry_type(spec: OpticalSpec) -> str | None:
    for field in (spec.physics.structure_type, spec.physics.physical_system):
        if isinstance(field, StatusField) and field.status != "missing" and field.value:
            return str(field.value)
    return None


def _extract_dimensions(text: str) -> dict[str, str]:
    dimensions: dict[str, str] = {}
    patterns = {
        "width": r"(?:width|宽度)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "height": r"(?:height|高度)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "length": r"(?:length|长度)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "diameter": r"(?:diameter|直径)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "radius": r"(?:radius|半径)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "period": r"(?:period|周期)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
        "focal_length": r"(?:focal length|焦距)\s*[:=]?\s*([0-9.]+\s*(?:nm|um|µm|mm))",
    }
    for name, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            dimensions[name] = re.sub(r"\s+", " ", match.group(1)).strip()
    return dimensions


def _infer_units(text: str) -> str:
    match = re.search(r"\b(nm|um|µm|mm)\b", text, flags=re.IGNORECASE)
    return match.group(1) if match else "nm"


def _draft_fields_present(draft: dict[str, Any]) -> list[str]:
    fields: list[str] = []
    for section in ("task", "physics", "geometry_material", "simulation", "output"):
        section_value = draft.get(section, {})
        if not isinstance(section_value, dict):
            continue
        for name, payload in section_value.items():
            if isinstance(payload, dict) and payload.get("status") != "missing":
                fields.append(f"{section}.{name}")
    return sorted(fields)


def _material_names(draft: dict[str, Any]) -> list[str]:
    material_payload = draft.get("geometry_material", {}).get("material_system", {}).get("value")
    if not isinstance(material_payload, dict):
        return []
    names: list[str] = []
    for item in material_payload.get("materials", []):
        if isinstance(item, dict) and item.get("name"):
            names.append(str(item["name"]))
    return sorted(dict.fromkeys(names))


def _handoff_safety_flags(review_result: RequirementReviewResult) -> dict[str, bool]:
    return {
        "external_llm_called": bool(review_result.safety_flags.get("external_llm_called")),
        **SAFETY_FLAGS,
    }


def _string_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    return [str(value)]
