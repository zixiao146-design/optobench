"""Merge requirement-intake answers into a review-only draft OpticalSpec."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from typing import Any

from pydantic import BaseModel

from optical_spec_agent.models.base import StatusField
from optical_spec_agent.models.spec import OpticalSpec
from optical_spec_agent.requirements.intake import (
    ExtractedConstraint,
    MaterialReference,
    RequirementIntakeResult,
)
from optical_spec_agent.validators.spec_validator import SpecValidator

from .handoff import (
    DraftHandoffStatus,
    build_adapter_preview_request,
    build_validation_preview_input,
    build_workflow_plan_request,
)
from .review import RequirementAnswer, RequirementReviewRequest, RequirementReviewResult


SPEC_FIELD_PATHS: set[str] = {
    f"task.{name}" for name in ("task_name", "task_type", "research_goal")
} | {
    f"physics.{name}"
    for name in (
        "physical_system",
        "physical_mechanism",
        "model_dimension",
        "structure_type",
    )
} | {
    f"geometry_material.{name}"
    for name in (
        "geometry_definition",
        "material_system",
        "material_model",
        "substrate_or_film_info",
        "particle_info",
        "gap_medium",
        "key_parameters",
    )
} | {
    f"simulation.{name}"
    for name in (
        "solver_method",
        "software_tool",
        "sweep_plan",
        "excitation_source",
        "source_setting",
        "polarization",
        "incident_direction",
        "boundary_condition",
        "symmetry_setting",
        "mesh_setting",
        "stability_setting",
        "monitor_setting",
    )
} | {
    f"output.{name}" for name in ("output_observables", "postprocess_target")
}

ANSWER_FIELD_ALIASES: dict[str, str] = {
    "application": "physics.physical_system",
    "application_hint": "physics.physical_system",
    "application_domain": "physics.physical_system",
    "task": "task.research_goal",
    "task_goal": "task.research_goal",
    "research_goal": "task.research_goal",
    "task_type": "task.task_type",
    "wavelength": "simulation.source_setting",
    "wavelength_range": "simulation.source_setting",
    "material": "geometry_material.material_system",
    "materials": "geometry_material.material_system",
    "material_system": "geometry_material.material_system",
    "geometry": "geometry_material.geometry_definition",
    "geometry_or_dimensions": "geometry_material.geometry_definition",
    "dimensions": "geometry_material.geometry_definition",
    "solver": "simulation.software_tool",
    "solver_or_method": "simulation.software_tool",
    "solver_method": "simulation.solver_method",
    "source": "simulation.excitation_source",
    "source_type": "simulation.excitation_source",
    "source_pulse": "simulation.source_setting",
    "boundary": "simulation.boundary_condition",
    "boundary_conditions": "simulation.boundary_condition",
    "mesh": "simulation.mesh_setting",
    "mesh_resolution": "simulation.mesh_setting",
    "resolution": "simulation.mesh_setting",
    "monitor": "simulation.monitor_setting",
    "monitor_setting": "simulation.monitor_setting",
    "observable": "output.output_observables",
    "observables": "output.output_observables",
    "output": "output.output_observables",
    "output_observable_or_monitor": "output.output_observables",
    "polarization": "simulation.polarization",
    "material_optical_constants": "geometry_material.material_model",
}

APPLICATION_TO_STRUCTURE: dict[str, tuple[str, str]] = {
    "waveguide": ("waveguide", "waveguide"),
    "thin_film": ("thin_film", "film"),
    "ar_coating": ("thin_film", "film"),
    "fiber_coupling": ("waveguide", "waveguide"),
    "polarization": ("optical_system", "other"),
    "plasmonics": ("single_particle", "single_particle"),
    "metasurface": ("metasurface", "metasurface"),
    "lens": ("lens", "lens"),
    "photonic_crystal": ("photonic_crystal", "photonic_crystal"),
}

SOLVER_TO_METHOD: dict[str, str] = {
    "meep": "fdtd",
    "mpb": "band_structure",
    "gmsh": "mesh",
    "elmer": "fem",
    "optiland": "ray_trace",
}

SAFETY_FALSE_FLAGS: dict[str, bool] = {
    "external_solver_executed": False,
    "upload_performed": False,
    "tag_or_release_action_performed": False,
    "production_grade_validation_claimed": False,
    "formal_convergence_proof_claimed": False,
    "optical_correctness_claimed": False,
}


def review_requirement_answers(request: RequirementReviewRequest) -> RequirementReviewResult:
    """Merge intake output and user answers into a draft/review-only spec."""

    intake = _coerce_intake(request.intake_result)
    answers = list(request.answers)
    draft_id = request.draft_id or _stable_draft_id(intake, answers)
    spec = OpticalSpec()
    provenance: dict[str, list[dict[str, Any]]] = {}
    warnings: list[str] = [
        "Draft OpticalSpec is review-only and may be incomplete.",
        "No solver execution, upload, tag, or release action was performed.",
    ]
    conflicts: list[dict[str, Any]] = []
    applied_answers: list[dict[str, Any]] = []
    unmapped_answers: list[dict[str, Any]] = []

    _set_field(
        spec,
        "task.research_goal",
        intake.original_text,
        "confirmed",
        "Original requirement text captured by deterministic intake.",
        provenance,
        "deterministic_intake",
    )
    _set_field(
        spec,
        "task.task_name",
        _task_name(intake.original_text),
        "inferred",
        "Short task name inferred from requirement text for draft review.",
        provenance,
        "deterministic_keyword",
    )

    if _has_simulation_intent(intake):
        _set_field(
            spec,
            "task.task_type",
            "simulation",
            "inferred",
            "Task type inferred from solver/application hints; review required.",
            provenance,
            "deterministic_keyword",
        )

    merged_constraints = _constraints_as_rows(intake.extracted_constraints)
    _apply_intake_constraints(spec, intake.extracted_constraints, provenance)
    _apply_material_references(spec, intake.material_references, provenance, warnings)
    _record_rag_provenance(intake, provenance)
    _record_llm_provenance(intake, provenance)

    for answer in answers:
        if answer.status in {"skipped", "unknown"}:
            unanswered_note = _answer_row(answer, mapped_path=None, applied=False)
            unanswered_note["warning"] = "Answer was skipped or marked unknown."
            applied_answers.append(unanswered_note)
            continue

        mapped_path = _map_answer_field(answer.field_name)
        if mapped_path is None:
            row = _answer_row(answer, mapped_path=None, applied=False)
            row["warning"] = "Unmapped answer field_name was preserved but not forced into OpticalSpec."
            unmapped_answers.append(row)
            warnings.append(f"Unmapped answer field_name preserved for review: {answer.field_name}")
            continue

        existing = _get_status_field(spec, mapped_path)
        answer_value = _answer_value(answer)
        conflict = _maybe_conflict(
            existing=existing,
            path=mapped_path,
            answer=answer,
            answer_value=answer_value,
        )
        if conflict:
            conflicts.append(conflict)
            provenance.setdefault("user_answer", []).append(
                {
                    "field": mapped_path,
                    "source": "user_answer",
                    "status": answer.status,
                    "note": "User answer preserved as conflict evidence; deterministic value was not overwritten.",
                    "answer": answer.model_dump(mode="json"),
                }
            )
            _set_field(
                spec,
                mapped_path,
                {
                    "deterministic_value": _jsonable(existing.value if existing else None),
                    "user_value": _jsonable(answer_value),
                },
                "ambiguous",
                "Deterministic value and user answer disagree; review required. No overwrite policy is enabled.",
                provenance,
                "conflict_review",
                extra={"answer": answer.model_dump(mode="json")},
            )
            _mark_constraint_conflict(merged_constraints, mapped_path, answer, conflict)
        else:
            _set_field(
                spec,
                mapped_path,
                answer_value,
                answer.status,
                _answer_note(answer),
                provenance,
                "user_answer",
                extra={"answer": answer.model_dump(mode="json")},
            )
            _append_merged_constraint(merged_constraints, mapped_path, answer, answer_value)

            _apply_answer_side_effects(spec, mapped_path, answer_value, answer, provenance)

        applied_answers.append(_answer_row(answer, mapped_path=mapped_path, applied=True))

    spec.collect_all()
    validation_preview = _validation_preview(spec, conflicts, unmapped_answers, warnings)
    unanswered_questions = _unanswered_questions(intake, answers) if request.include_unanswered else []
    if unanswered_questions:
        warnings.append("Some missing-input questions remain unanswered.")

    draft_status = "needs_review" if (
        conflicts
        or unmapped_answers
        or unanswered_questions
        or validation_preview["warnings"]
        or validation_preview["missing_fields"]
        or validation_preview["errors"]
    ) else "reviewable_draft"

    safety_flags = {
        "external_llm_called": bool(intake.external_llm_called),
        "new_external_llm_call_performed": False,
        **SAFETY_FALSE_FLAGS,
    }
    draft_payload = spec.to_flat_dict()
    draft_payload["_draft_metadata"] = {
        "draft_id": draft_id,
        "draft_status": draft_status,
        "review_only": True,
        "not_production_ready": True,
        "not_solver_ready": True,
        "provenance": provenance,
        "conflicts": conflicts,
        "unmapped_answers": unmapped_answers,
        "safety_flags": safety_flags,
    }

    provenance_summary = _provenance_summary(provenance, intake)
    if request.target_adapter:
        provenance_summary["target_adapter"] = {
            "value": request.target_adapter,
            "note": "Recorded for guarded preview handoff only; no adapter generation or solver execution was performed by review.",
        }

    result = RequirementReviewResult(
        draft_id=draft_id,
        merged_constraints=merged_constraints,
        unanswered_questions=unanswered_questions,
        applied_answers=applied_answers,
        unmapped_answers=unmapped_answers,
        conflicts=conflicts,
        draft_optical_spec=draft_payload,
        draft_status=draft_status,
        validation_preview=validation_preview,
        safety_flags=safety_flags,
        provenance_summary=provenance_summary,
        recommended_next_actions=_recommended_next_actions(
            draft_status=draft_status,
            has_unanswered=bool(unanswered_questions),
            has_conflicts=bool(conflicts),
            target_adapter=request.target_adapter,
        ),
    )
    result.handoff_readiness = _handoff_readiness(result, request.target_adapter)
    return result


def _coerce_intake(value: RequirementIntakeResult | dict[str, Any]) -> RequirementIntakeResult:
    if isinstance(value, RequirementIntakeResult):
        return value
    if "intake" in value and isinstance(value["intake"], dict):
        value = value["intake"]
    return RequirementIntakeResult.model_validate(value)


def _stable_draft_id(intake: RequirementIntakeResult, answers: list[RequirementAnswer]) -> str:
    payload = {
        "original_text": intake.original_text,
        "answers": [answer.model_dump(mode="json") for answer in answers],
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return f"draft-{digest[:12]}"


def _task_name(text: str) -> str:
    compact = " ".join(text.split())
    return compact[:80] if compact else "Draft optical requirement"


def _has_simulation_intent(intake: RequirementIntakeResult) -> bool:
    return any(item.name == "solver_hint" for item in intake.extracted_constraints) or bool(
        intake.application_domain_candidates
    )


def _constraints_as_rows(constraints: list[ExtractedConstraint]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in constraints:
        row = item.model_dump(mode="json")
        row["source"] = item.provenance
        row["needs_review"] = item.status in {"ambiguous", "missing"}
        rows.append(row)
    return rows


def _apply_intake_constraints(
    spec: OpticalSpec,
    constraints: list[ExtractedConstraint],
    provenance: dict[str, list[dict[str, Any]]],
) -> None:
    for item in constraints:
        if item.name == "wavelength" and item.value is not None:
            _set_field(
                spec,
                "simulation.source_setting",
                {
                    "wavelength": item.value,
                    "unit": item.unit or "nm",
                    "description": "Partial source setting from deterministic wavelength extraction; source type still requires review.",
                },
                item.status,
                "Only wavelength is populated; review source type and bandwidth before preview generation.",
                provenance,
                item.provenance,
                extra={"constraint": item.model_dump(mode="json")},
            )
            _set_field(
                spec,
                "simulation.sweep_plan",
                {
                    "sweep_type": "wavelength",
                    "variable": "wavelength",
                    "range_start": item.value,
                    "range_end": item.value,
                    "unit": item.unit or "nm",
                    "description": "Single wavelength extracted from requirement text.",
                },
                "inferred",
                "Single-point wavelength draft; review wavelength range if a sweep is required.",
                provenance,
                item.provenance,
                extra={"constraint": item.model_dump(mode="json")},
            )
        elif item.name == "solver_hint" and item.value:
            solver = str(item.value)
            _set_field(
                spec,
                "simulation.software_tool",
                solver,
                item.status,
                "Solver/software hint inferred from requirement text; no solver is executed.",
                provenance,
                item.provenance,
                extra={"constraint": item.model_dump(mode="json")},
            )
            method = SOLVER_TO_METHOD.get(solver)
            if method:
                _set_field(
                    spec,
                    "simulation.solver_method",
                    method,
                    "inferred",
                    "Solver method inferred from software hint; review before preview handoff.",
                    provenance,
                    item.provenance,
                    extra={"constraint": item.model_dump(mode="json")},
                )
        elif item.name == "application_hint" and item.value:
            app = str(item.value)
            physical_system, structure_type = APPLICATION_TO_STRUCTURE.get(app, (app, "other"))
            _set_field(
                spec,
                "physics.physical_system",
                physical_system,
                item.status,
                "Physical system inferred from application hint; review required.",
                provenance,
                item.provenance,
                extra={"constraint": item.model_dump(mode="json")},
            )
            _set_field(
                spec,
                "physics.structure_type",
                structure_type,
                "inferred",
                "Structure type inferred from application hint; review required.",
                provenance,
                item.provenance,
                extra={"constraint": item.model_dump(mode="json")},
            )


def _apply_material_references(
    spec: OpticalSpec,
    references: list[MaterialReference],
    provenance: dict[str, list[dict[str, Any]]],
    warnings: list[str],
) -> None:
    concrete = [item for item in references if item.status != "missing"]
    if not concrete:
        return
    materials = [
        {
            "name": item.name,
            "source": item.source,
            "status": item.status,
            "provenance": item.provenance,
            "user_must_verify": item.user_must_verify,
            "note": item.note,
        }
        for item in concrete
    ]
    _set_field(
        spec,
        "geometry_material.material_system",
        {
            "materials": materials,
            "description": "Draft material references from requirement intake; verify all optical constants.",
        },
        "inferred",
        "Material references are draft/design-assist only and must be verified by the user.",
        provenance,
        "deterministic_material_keyword",
        extra={"material_references": [item.model_dump(mode="json") for item in concrete]},
    )
    if any(item.user_must_verify for item in concrete):
        warnings.append("Material references remain user_must_verify=true and are not production material data.")


def _record_rag_provenance(
    intake: RequirementIntakeResult,
    provenance: dict[str, list[dict[str, Any]]],
) -> None:
    if not intake.retrieved_context:
        return
    provenance.setdefault("local_rag", []).extend(
        {
            "source_id": item.get("source_id"),
            "title": item.get("title"),
            "score": item.get("score"),
            "status": "retrieval_evidence_only",
        }
        for item in intake.retrieved_context
    )


def _record_llm_provenance(
    intake: RequirementIntakeResult,
    provenance: dict[str, list[dict[str, Any]]],
) -> None:
    if not intake.llm_suggestions:
        return
    provenance.setdefault("llm_proposed", []).extend(
        {
            "status": item.get("status", "proposed") if isinstance(item, dict) else "proposed",
            "confirmed": False,
            "note": "LLM suggestions remain proposed/not confirmed and are not merged into confirmed fields.",
        }
        for item in intake.llm_suggestions
    )


def _map_answer_field(field_name: str) -> str | None:
    normalized = field_name.strip()
    if normalized in SPEC_FIELD_PATHS:
        return normalized
    key = _slug(normalized)
    if key in ANSWER_FIELD_ALIASES:
        return ANSWER_FIELD_ALIASES[key]
    dotted = normalized.replace("/", ".")
    if dotted in SPEC_FIELD_PATHS:
        return dotted
    return None


def _answer_value(answer: RequirementAnswer) -> Any:
    if answer.unit and answer.value is not None and not isinstance(answer.value, (dict, list)):
        return {"value": answer.value, "unit": answer.unit}
    return answer.value


def _answer_note(answer: RequirementAnswer) -> str:
    note = answer.note or "User-provided answer applied to draft review field."
    return f"{note} Provenance: {answer.provenance}."


def _maybe_conflict(
    *,
    existing: StatusField | None,
    path: str,
    answer: RequirementAnswer,
    answer_value: Any,
) -> dict[str, Any] | None:
    if existing is None or existing.status in {"missing", "ambiguous", "needs_review"}:
        return None
    if answer.status not in {"user_confirmed", "user_provided"}:
        return None
    if existing.value is None:
        return None
    if _normalize_value(existing.value) == _normalize_value(answer_value):
        return None
    return {
        "field": path,
        "deterministic_value": _jsonable(existing.value),
        "user_value": _jsonable(answer_value),
        "deterministic_status": existing.status,
        "user_status": answer.status,
        "resolution": "preserve_both_values; mark_field_ambiguous_needs_review; no_override_policy_enabled",
        "question_id": answer.question_id,
    }


def _mark_constraint_conflict(
    rows: list[dict[str, Any]],
    path: str,
    answer: RequirementAnswer,
    conflict: dict[str, Any],
) -> None:
    matched = False
    for row in rows:
        if _constraint_to_path(row.get("name")) == path:
            row["status"] = "ambiguous"
            row["needs_review"] = True
            row["conflict"] = conflict
            matched = True
    if not matched:
        rows.append(
            {
                "name": path,
                "value": None,
                "unit": answer.unit,
                "status": "ambiguous",
                "provenance": "user_answer_conflict",
                "needs_review": True,
                "conflict": conflict,
            }
        )


def _append_merged_constraint(
    rows: list[dict[str, Any]],
    path: str,
    answer: RequirementAnswer,
    value: Any,
) -> None:
    rows.append(
        {
            "name": path,
            "value": _jsonable(value),
            "unit": answer.unit,
            "status": answer.status,
            "provenance": answer.provenance,
            "note": answer.note,
            "needs_review": False,
            "question_id": answer.question_id,
        }
    )


def _constraint_to_path(name: Any) -> str | None:
    if name == "wavelength":
        return "simulation.source_setting"
    if name == "solver_hint":
        return "simulation.software_tool"
    if name == "application_hint":
        return "physics.physical_system"
    return str(name) if isinstance(name, str) and "." in name else None


def _apply_answer_side_effects(
    spec: OpticalSpec,
    path: str,
    value: Any,
    answer: RequirementAnswer,
    provenance: dict[str, list[dict[str, Any]]],
) -> None:
    if path == "simulation.software_tool" and isinstance(value, str):
        method = SOLVER_TO_METHOD.get(value.lower())
        if method:
            existing = _get_status_field(spec, "simulation.solver_method")
            if existing is None or existing.status == "missing":
                _set_field(
                    spec,
                    "simulation.solver_method",
                    method,
                    "inferred",
                    "Solver method inferred from user-provided software tool; review required.",
                    provenance,
                    "user_answer_inference",
                    extra={"answer": answer.model_dump(mode="json")},
                )
    if path == "physics.physical_system" and isinstance(value, str):
        physical_system, structure_type = APPLICATION_TO_STRUCTURE.get(value.lower(), (value, "other"))
        _set_field(
            spec,
            "physics.physical_system",
            physical_system,
            answer.status,
            _answer_note(answer),
            provenance,
            "user_answer",
            extra={"answer": answer.model_dump(mode="json")},
        )
        existing = _get_status_field(spec, "physics.structure_type")
        if existing is None or existing.status == "missing":
            _set_field(
                spec,
                "physics.structure_type",
                structure_type,
                "inferred",
                "Structure type inferred from user-provided application; review required.",
                provenance,
                "user_answer_inference",
                extra={"answer": answer.model_dump(mode="json")},
            )


def _set_field(
    spec: OpticalSpec,
    path: str,
    value: Any,
    status: str,
    note: str,
    provenance: dict[str, list[dict[str, Any]]],
    source: str,
    *,
    extra: dict[str, Any] | None = None,
) -> None:
    section_name, field_name = path.split(".", 1)
    section = getattr(spec, section_name)
    setattr(section, field_name, StatusField(value=value, status=status, note=note))
    item = {"field": path, "source": source, "status": status, "note": note}
    if extra:
        item.update(_jsonable(extra))
    provenance.setdefault(source, []).append(item)


def _get_status_field(spec: OpticalSpec, path: str) -> StatusField | None:
    section_name, field_name = path.split(".", 1)
    section = getattr(spec, section_name, None)
    if section is None:
        return None
    value = getattr(section, field_name, None)
    return value if isinstance(value, StatusField) else None


def _answer_row(answer: RequirementAnswer, *, mapped_path: str | None, applied: bool) -> dict[str, Any]:
    payload = answer.model_dump(mode="json")
    payload["mapped_path"] = mapped_path
    payload["applied_to_draft_spec"] = applied
    return payload


def _unanswered_questions(
    intake: RequirementIntakeResult,
    answers: list[RequirementAnswer],
) -> list[dict[str, Any]]:
    answered_ids = {answer.question_id for answer in answers if answer.status not in {"skipped", "unknown"}}
    answered_fields: set[str] = set()
    for answer in answers:
        if answer.status in {"skipped", "unknown"}:
            continue
        answered_fields.update(_answer_field_keys(answer.field_name))
    rows: list[dict[str, Any]] = []
    for missing_input in intake.missing_inputs:
        question_id = f"missing:{_slug(missing_input)}"
        if question_id in answered_ids or _answer_field_keys(missing_input) & answered_fields:
            continue
        rows.append(
            {
                "question_id": question_id,
                "field_name": missing_input,
                "source": "missing_inputs",
                "status": "unanswered",
            }
        )
    for index, question in enumerate(intake.recommended_questions):
        question_id = f"question:{index}:{hashlib.sha1(question.encode('utf-8')).hexdigest()[:8]}"
        field_name = _field_from_question(question)
        if question_id in answered_ids or _slug(field_name) in answered_fields:
            continue
        rows.append(
            {
                "question_id": question_id,
                "field_name": field_name,
                "question": question,
                "source": "recommended_questions",
                "status": "unanswered",
            }
        )
    return rows


def _field_from_question(question: str) -> str:
    lowered = question.lower()
    if any(token in lowered for token in ("geometry", "dimension", "尺寸", "几何")):
        return "geometry_or_dimensions"
    if any(token in lowered for token in ("application", "domain", "应用")):
        return "application_domain"
    if any(token in lowered for token in ("solver", "numerical method", "method", "求解器", "方法")):
        return "solver_or_method"
    if any(token in lowered for token in ("boundary", "边界")):
        return "boundary_conditions"
    if any(token in lowered for token in ("source", "光源")):
        return "source_type"
    if any(token in lowered for token in ("monitor", "observable", "输出", "观测", "监视")):
        return "output_observable_or_monitor"
    if any(token in lowered for token in ("mesh", "resolution", "网格", "分辨率")):
        return "mesh_resolution"
    if any(token in lowered for token in ("wavelength", "波长")):
        return "wavelength_range"
    if any(token in lowered for token in ("material", "材料", "n/k", "refractive")):
        return "material_system"
    return "review_notes"


def _answer_field_keys(field_name: str) -> set[str]:
    """Return equivalence keys for answering missing-input review prompts."""

    keys = {_slug(field_name)}
    mapped = _map_answer_field(field_name)
    if mapped:
        keys.add(_slug(mapped))
    aliases = {
        "application": {"application", "application_domain", "application_hint", "physics_physical_system"},
        "application_domain": {"application", "application_domain", "application_hint", "physics_physical_system"},
        "application_hint": {"application", "application_domain", "application_hint", "physics_physical_system"},
        "solver": {"solver", "solver_or_method", "solver_method", "simulation_software_tool", "simulation_solver_method"},
        "solver_or_method": {"solver", "solver_or_method", "solver_method", "simulation_software_tool", "simulation_solver_method"},
        "solver_method": {"solver", "solver_or_method", "solver_method", "simulation_solver_method"},
        "monitor": {"monitor", "monitor_setting", "output_observable_or_monitor", "output_observables", "simulation_monitor_setting"},
        "monitor_setting": {"monitor", "monitor_setting", "output_observable_or_monitor", "output_observables", "simulation_monitor_setting"},
        "observable": {"observable", "observables", "output", "output_observable_or_monitor", "output_observables"},
        "observables": {"observable", "observables", "output", "output_observable_or_monitor", "output_observables"},
        "output": {"observable", "observables", "output", "output_observable_or_monitor", "output_observables"},
        "output_observable_or_monitor": {
            "monitor",
            "monitor_setting",
            "observable",
            "observables",
            "output",
            "output_observable_or_monitor",
            "output_observables",
        },
        "mesh": {"mesh", "mesh_or_resolution", "mesh_resolution", "resolution", "simulation_mesh_setting"},
        "mesh_resolution": {"mesh", "mesh_or_resolution", "mesh_resolution", "resolution", "simulation_mesh_setting"},
        "resolution": {"mesh", "mesh_or_resolution", "mesh_resolution", "resolution", "simulation_mesh_setting"},
        "material": {"material", "materials", "material_system", "geometry_material_material_system"},
        "materials": {"material", "materials", "material_system", "geometry_material_material_system"},
        "material_system": {"material", "materials", "material_system", "geometry_material_material_system"},
    }
    expanded = set(keys)
    for key in list(keys):
        expanded.update(aliases.get(key, set()))
    return expanded


def _validation_preview(
    spec: OpticalSpec,
    conflicts: list[dict[str, Any]],
    unmapped_answers: list[dict[str, Any]],
    warnings: list[str],
) -> dict[str, Any]:
    try:
        validated = SpecValidator().validate(spec)
        errors = list(validated.validation_status.errors)
        validator_warnings = list(validated.validation_status.warnings)
        missing_fields = list(validated.missing_fields)
    except Exception as exc:  # noqa: BLE001 - draft review should report clean diagnostics.
        errors = [str(exc)]
        validator_warnings = []
        missing_fields = spec.collect_missing_fields()

    combined_warnings = [
        *warnings,
        *validator_warnings,
        *(
            "Conflict requires review before preview handoff: " + item["field"]
            for item in conflicts
        ),
        *(
            "Unmapped answer preserved outside OpticalSpec: " + item["field_name"]
            for item in unmapped_answers
        ),
    ]
    return {
        "status": "needs_review" if errors or missing_fields or combined_warnings else "reviewable",
        "schema_validation_passed": not errors,
        "is_complete": not missing_fields and not conflicts and not unmapped_answers,
        "production_ready": False,
        "solver_ready": False,
        "errors": _unique(errors),
        "warnings": _unique(combined_warnings),
        "missing_fields": _unique(missing_fields),
        "validator": "SpecValidator",
        "note": "Validation preview is safe/no-solver and does not prove optical correctness.",
    }


def _provenance_summary(
    provenance: dict[str, list[dict[str, Any]]],
    intake: RequirementIntakeResult,
) -> dict[str, Any]:
    counts = Counter({key: len(value) for key, value in provenance.items()})
    return {
        "sources": dict(sorted(counts.items())),
        "deterministic_constraint_count": len(intake.extracted_constraints),
        "material_reference_count": len(intake.material_references),
        "rag_context_count": len(intake.retrieved_context),
        "llm_suggestion_count": len(intake.llm_suggestions),
        "llm_suggestions_confirmed": False,
        "review_policy": "draft_only_no_confirmed_override",
    }


def _recommended_next_actions(
    *,
    draft_status: str,
    has_unanswered: bool,
    has_conflicts: bool,
    target_adapter: str | None,
) -> list[str]:
    actions = [
        "Review draft_optical_spec before any preview handoff.",
        "Validate draft spec with /api/validate when required fields are complete.",
        "Do not run solvers until explicit solver approval is granted.",
    ]
    if has_unanswered:
        actions.insert(1, "Answer remaining missing-input questions.")
    if has_conflicts:
        actions.insert(1, "Resolve ambiguous/conflicting fields before adapter preview.")
    if target_adapter:
        actions.append(
            f"Use /api/adapter-preview with tool={target_adapter} only as a guarded scaffold preview."
        )
    else:
        actions.append("Use /api/adapter-preview or /api/workflow-plan only for guarded local previews.")
    if draft_status == "reviewable_draft":
        actions.append("Draft is reviewable but remains non-production and not solver-ready.")
    return actions


def _handoff_readiness(result: RequirementReviewResult, target_adapter: str | None) -> dict[str, Any]:
    validation = build_validation_preview_input(result)
    adapter_request = build_adapter_preview_request(result, target_adapter, attempt=bool(target_adapter))
    workflow_request = build_workflow_plan_request(result, target_adapter, attempt=True)
    adapter_status = adapter_request["status"]
    workflow_status = workflow_request["status"]
    return {
        "schema_version": "requirement_review_handoff_readiness.v0.1",
        "source_of_truth": "backend:requirements.review_service",
        "preview_only": True,
        "status_legend": {
            "ok": "Preview path is available, while still review-only.",
            "warn": "Preview path is available with warnings that must remain visible.",
            "blocked": "Preview path is disabled until blockers are addressed.",
            "not_applicable": "Preview path was intentionally not evaluated and is not a failure.",
        },
        "status_examples": [
            {"status": "ok", "meaning": "Preview path is available, while still review-only."},
            {"status": "warn", "meaning": "Preview path is available with visible warnings."},
            {"status": "blocked", "meaning": "Preview path is disabled until blockers are resolved."},
            {"status": "not_applicable", "meaning": "Preview path was intentionally not evaluated and is not a failure."},
        ],
        "validate_preview": _handoff_entry(
            validation,
            recommended_next_actions=[
                "Review validation warnings before preview handoff.",
                "Answer missing fields before treating the draft as complete.",
            ],
        ),
        "adapter_preview": _handoff_entry(
            adapter_status,
            target_adapter=adapter_request.get("target_adapter") or target_adapter,
            missing_fields=[
                *_string_list(adapter_status.input_summary.get("missing_fields")),
                *_string_list(adapter_status.preview_artifact_summary.get("missing_required")),
            ],
            recommended_next_actions=_adapter_readiness_actions(adapter_status, target_adapter),
        ),
        "workflow_plan": _handoff_entry(
            workflow_status,
            workflow_plan_input_source=workflow_request.get("input_source", "draft_review_result"),
            recommended_next_actions=[
                "Review workflow-plan input before using preview output.",
                "Missing fields remain visible in the workflow-plan prompt.",
            ],
        ),
        "safety_flags": {
            "external_solver_executed": False,
            "new_external_llm_call_performed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
        },
    }


def _handoff_entry(
    status: DraftHandoffStatus,
    *,
    target_adapter: str | None = None,
    workflow_plan_input_source: str | None = None,
    missing_fields: list[str] | None = None,
    recommended_next_actions: list[str] | None = None,
) -> dict[str, Any]:
    entry = {
        "status": status.status,
        "warnings": _unique(_string_list(status.warnings)),
        "blockers": _unique(_string_list(status.blockers)),
        "missing_fields": _unique(missing_fields or _string_list(status.input_summary.get("missing_fields"))),
        "recommended_next_actions": _unique(recommended_next_actions or []),
        "preview_only": True,
        "safety_flags": status.safety_flags,
    }
    if target_adapter is not None:
        entry["target_adapter"] = target_adapter
    if workflow_plan_input_source is not None:
        entry["workflow_plan_input_source"] = workflow_plan_input_source
    return entry


def _adapter_readiness_actions(status: DraftHandoffStatus, target_adapter: str | None) -> list[str]:
    if status.status == "not_applicable":
        return ["Select a target adapter to evaluate adapter-preview readiness."]
    if "adapter_preview:unsupported_adapter" in status.blockers:
        return ["Choose a supported adapter before requesting adapter preview."]
    if status.blockers:
        return [f"Provide fields required by {target_adapter or 'the selected adapter'} before adapter preview."]
    if status.warnings:
        return ["Review adapter-preview warnings before requesting preview."]
    return ["Adapter-preview can be requested manually as a guarded preview action."]


def _string_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    return [str(value)]


def _normalize_value(value: Any) -> str:
    return json.dumps(_jsonable(value), sort_keys=True, ensure_ascii=False).lower()


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    return value


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", value.strip().lower()).strip("_")


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            result.append(value)
            seen.add(value)
    return result
