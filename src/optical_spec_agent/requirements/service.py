"""Requirement intake service for local preview workflows."""

from __future__ import annotations

import re
from typing import Any

from optical_spec_agent.llm.providers import (
    BaseExternalLLMProvider,
    ExternalLLMResult,
    build_external_llm_provider_from_env,
)
from optical_spec_agent.materials.catalog import list_materials
from optical_spec_agent.materials.user_library import (
    UserMaterialRecord,
    merge_material_libraries,
    parse_user_material_csv,
    parse_user_material_json,
    parse_user_material_text,
    validate_user_material_records,
)
from optical_spec_agent.rag.index import LocalRagIndex, build_default_rag_documents

from .intake import ExtractedConstraint, MaterialReference, RequirementIntakeRequest, RequirementIntakeResult


APPLICATION_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("waveguide", ("waveguide", "mode", "波导", "导模")),
    ("thin_film", ("thin film", "coating", "ar coating", "film stack", "薄膜", "增透膜")),
    ("fiber_coupling", ("fiber coupling", "mode overlap", "光纤耦合")),
    ("polarization", ("polarization", "jones", "偏振")),
    ("plasmonics", ("plasmon", "nanoparticle", "金纳米", "等离激元", "纳米颗粒")),
    ("photonic_crystal", ("photonic crystal", "band diagram", "mpb", "光子晶体", "能带")),
    ("lens", ("lens", "ray tracing", "optiland", "透镜", "光线追迹")),
    ("metasurface", ("metasurface", "metalens", "超表面", "超透镜")),
)

SOLVER_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("meep", ("meep", "fdtd")),
    ("mpb", ("mpb", "band structure", "eigenmode")),
    ("gmsh", ("gmsh", "mesh", "网格")),
    ("elmer", ("elmer", "fem")),
    ("optiland", ("optiland", "ray tracing", "光线追迹")),
)

MATERIAL_ALIASES: dict[str, tuple[str, ...]] = {
    "Si": ("si", "silicon", "硅"),
    "SiO2": ("sio2", "silica", "silicon dioxide", "二氧化硅", "氧化硅"),
    "Au": ("au", "gold", "金"),
    "Ag": ("ag", "silver", "银"),
    "TiO2": ("tio2", "titania", "二氧化钛"),
    "glass": ("glass", "bk7", "fused silica", "玻璃"),
    "air": ("air", "vacuum", "空气"),
    "water": ("water", "h2o", "水"),
}


def run_requirement_intake(
    request: RequirementIntakeRequest,
    material_library: Any | None = None,
    rag_index: LocalRagIndex | None = None,
    llm_provider: BaseExternalLLMProvider | None = None,
) -> RequirementIntakeResult:
    """Run deterministic requirement intake with optional local RAG and opt-in LLM."""

    text = request.text.strip()
    detected_language = request.language_hint or _detect_language(text)
    builtin_materials = list_materials()
    user_records = _parse_user_material_payload(request.user_materials)
    material_conflicts: list[dict[str, Any]] = []
    material_warnings: list[str] = []
    if request.material_source_mode in {"user", "merged"} or user_records:
        validation = validate_user_material_records(user_records)
        material_warnings.extend(validation.warnings)
        for record in validation.records:
            material_warnings.extend(record.warnings)
        merge = merge_material_libraries(builtin_materials, validation.records)
        material_conflicts.extend(merge.conflicts)
        material_warnings.extend(merge.warnings)

    constraints = _extract_constraints(text)
    materials = _extract_materials(text, builtin_materials, user_records)
    application_candidates = _detect_applications(text, request.application_hint)
    missing_inputs = _missing_inputs(constraints, materials, application_candidates)
    questions = _recommended_questions(missing_inputs, detected_language)
    retrieved_context: list[dict[str, Any]] = []
    if request.use_rag:
        index = rag_index or LocalRagIndex(build_default_rag_documents())
        retrieved_context = [
            item.model_dump()
            for item in index.search(text, top_k=request.top_k_context)
        ]

    llm_result = _maybe_run_llm(request, constraints, retrieved_context, llm_provider)
    llm_suggestions: list[dict[str, Any]] = []
    if llm_result.content:
        llm_suggestions.append(
            {
                "status": "draft",
                "content": llm_result.content,
                "provider": llm_result.provider,
                "model": llm_result.model,
            }
        )

    conflicts = list(material_conflicts)
    if llm_result.called and llm_result.content:
        conflicts.extend(_detect_llm_conflicts(llm_result.content, constraints))

    warnings = [*material_warnings, *llm_result.warnings]
    confidence = _confidence(constraints, materials, application_candidates)
    draft_fields = {
        "draft_status": "proposed",
        "application_domain_candidates": application_candidates,
        "materials": [item.name for item in materials],
        "constraints": [item.model_dump() for item in constraints],
        "solver_hints": [
            item.value for item in constraints if item.name == "solver_hint" and item.value is not None
        ],
        "not_confirmed_by_llm": True,
    }

    return RequirementIntakeResult(
        original_text=text,
        detected_language=detected_language,
        application_domain_candidates=application_candidates,
        extracted_constraints=constraints,
        material_references=materials,
        missing_inputs=missing_inputs,
        recommended_questions=questions,
        retrieved_context=retrieved_context,
        llm_used=llm_result.called,
        external_llm_called=llm_result.called,
        llm_suggestions=llm_suggestions,
        conflicts=conflicts,
        safety_flags={
            "external_llm_called": llm_result.called,
            "external_solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
        },
        draft_optical_spec_fields=draft_fields,
        confidence=confidence,
    ).model_copy(
        update={
            "recommended_questions": _unique([*questions, *warnings]),
        }
    )


def _detect_language(text: str) -> str:
    return "zh-CN" if re.search(r"[\u4e00-\u9fff]", text) else "en"


def _extract_constraints(text: str) -> list[ExtractedConstraint]:
    constraints: list[ExtractedConstraint] = []
    for value, unit in _wavelengths_nm(text):
        constraints.append(
            ExtractedConstraint(
                name="wavelength",
                value=value,
                unit="nm",
                status="confirmed",
                provenance=f"deterministic_regex:{unit}",
            )
        )
    for solver, keywords in SOLVER_KEYWORDS:
        if _contains_any(text, keywords):
            constraints.append(
                ExtractedConstraint(
                    name="solver_hint",
                    value=solver,
                    unit=None,
                    status="inferred",
                    provenance="deterministic_keyword",
                    note="Solver hint is inferred from requirement text; no solver is executed.",
                )
            )
    for app, keywords in APPLICATION_KEYWORDS:
        if _contains_any(text, keywords):
            constraints.append(
                ExtractedConstraint(
                    name="application_hint",
                    value=app,
                    unit=None,
                    status="inferred",
                    provenance="deterministic_keyword",
                )
            )
    if not any(item.name == "wavelength" for item in constraints):
        constraints.append(
            ExtractedConstraint(
                name="wavelength",
                value=None,
                unit="nm",
                status="missing",
                provenance="deterministic_missing_input",
                note="No wavelength or wavelength range was detected.",
            )
        )
    return constraints


def _extract_materials(
    text: str,
    builtin_materials: list[Any],
    user_records: list[UserMaterialRecord],
) -> list[MaterialReference]:
    references: list[MaterialReference] = []
    seen: set[str] = set()
    aliases = dict(MATERIAL_ALIASES)
    for material in builtin_materials:
        aliases.setdefault(material.display_name, tuple())
        aliases[material.display_name] = tuple([material.material_id, material.display_name, *material.aliases])
    for canonical, names in sorted(aliases.items(), key=lambda item: -max(len(v) for v in item[1])):
        if _contains_any(text, names):
            key = canonical.lower()
            if key not in seen:
                references.append(
                    MaterialReference(
                        name=canonical,
                        source="builtin",
                        status="confirmed",
                        provenance="deterministic_material_keyword",
                        user_must_verify=True,
                        note="Builtin material catalog is preview/design-assist; verify optical constants.",
                    )
                )
                seen.add(key)
    for record in user_records:
        if _contains_any(text, [record.name, *record.aliases]):
            key = record.name.lower()
            if key not in seen:
                references.append(
                    MaterialReference(
                        name=record.name,
                        source=record.provenance,
                        status="confirmed",
                        provenance="deterministic_user_material_keyword",
                        user_must_verify=True,
                        note="User material record must be verified by the user.",
                    )
                )
                seen.add(key)
    if not references:
        references.append(
            MaterialReference(
                name="material_system",
                source="unknown",
                status="missing",
                provenance="deterministic_missing_input",
                user_must_verify=True,
                note="No material was confidently detected.",
            )
        )
    return references


def _detect_applications(text: str, hint: str | None) -> list[str]:
    candidates = [app for app, keywords in APPLICATION_KEYWORDS if _contains_any(text, keywords)]
    if hint:
        candidates.insert(0, hint.strip())
    return _unique([item for item in candidates if item])


def _missing_inputs(
    constraints: list[ExtractedConstraint],
    materials: list[MaterialReference],
    applications: list[str],
) -> list[str]:
    missing: list[str] = []
    if not any(item.name == "wavelength" and item.status == "confirmed" for item in constraints):
        missing.append("wavelength_range")
    if not any(item.status == "confirmed" for item in materials):
        missing.append("material_system")
    if not any(item.name == "solver_hint" for item in constraints):
        missing.append("solver_or_method")
    if not applications:
        missing.append("application_domain")
    if "monitor_setting" not in {item.name for item in constraints}:
        missing.append("output_observable_or_monitor")
    return missing


def _recommended_questions(missing_inputs: list[str], language: str) -> list[str]:
    zh = language.startswith("zh")
    templates = {
        "wavelength_range": "请提供工作波长或扫描范围。" if zh else "What wavelength or sweep range should be used?",
        "material_system": "请确认核心材料、包层/基底和环境介质。" if zh else "Which core, cladding/substrate, and ambient materials should be used?",
        "solver_or_method": "请确认希望使用的求解方法或软件。" if zh else "Which solver or numerical method should be used?",
        "application_domain": "请确认应用场景，例如波导、薄膜、超表面或透镜。" if zh else "What is the application domain, such as waveguide, thin film, metasurface, or lens?",
        "output_observable_or_monitor": "请说明需要输出的观测量或监视器。" if zh else "Which observables or monitors should be reported?",
    }
    return [templates[item] for item in missing_inputs if item in templates]


def _maybe_run_llm(
    request: RequirementIntakeRequest,
    constraints: list[ExtractedConstraint],
    retrieved_context: list[dict[str, Any]],
    provider: BaseExternalLLMProvider | None,
) -> ExternalLLMResult:
    if not request.use_external_llm:
        return ExternalLLMResult(provider="none", called=False)
    llm = provider or build_external_llm_provider_from_env()
    prompt = _llm_prompt(request, constraints, retrieved_context)
    return llm.generate(prompt)


def _llm_prompt(
    request: RequirementIntakeRequest,
    constraints: list[ExtractedConstraint],
    retrieved_context: list[dict[str, Any]],
) -> str:
    return (
        "Draft optical requirement intake suggestions only. "
        "Do not mark fields confirmed. "
        f"Requirement: {request.text}\n"
        f"Deterministic constraints: {[item.model_dump() for item in constraints]}\n"
        f"Local context: {retrieved_context[:3]}"
    )


def _detect_llm_conflicts(content: str, constraints: list[ExtractedConstraint]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    deterministic_wavelengths = {
        str(int(item.value)) if isinstance(item.value, float) and item.value.is_integer() else str(item.value)
        for item in constraints
        if item.name == "wavelength" and item.value is not None
    }
    if deterministic_wavelengths and not any(value in content for value in deterministic_wavelengths):
        conflicts.append(
            {
                "type": "llm_draft_mismatch",
                "field": "wavelength",
                "resolution": "keep_deterministic_constraint; review_llm_suggestion",
            }
        )
    return conflicts


def _parse_user_material_payload(payload: Any | None) -> list[UserMaterialRecord]:
    if payload is None:
        return []
    if isinstance(payload, str):
        stripped = payload.strip()
        if not stripped:
            return []
        if stripped.startswith("{") or stripped.startswith("["):
            return parse_user_material_json(stripped)
        if "," in stripped.splitlines()[0]:
            return parse_user_material_csv(stripped)
        return parse_user_material_text(stripped)
    return parse_user_material_json(payload)


def _wavelengths_nm(text: str) -> list[tuple[float, str]]:
    pattern = re.compile(
        r"(?P<value>[0-9]+(?:\.[0-9]+)?)\s*(?P<unit>nm|nanometers?|纳米|um|microns?|micrometers?|\u00b5m|微米)",
        flags=re.IGNORECASE,
    )
    values: list[tuple[float, str]] = []
    for match in pattern.finditer(text):
        value = float(match.group("value"))
        unit = match.group("unit").lower()
        if unit in {"um", "micron", "microns", "micrometer", "micrometers", "\u00b5m", "微米"}:
            value *= 1000.0
        values.append((value, unit))
    return values


def _contains_any(text: str, keywords: tuple[str, ...] | list[str]) -> bool:
    lowered = text.lower()
    for keyword in keywords:
        if not keyword:
            continue
        key = keyword.lower()
        if re.search(r"[\u4e00-\u9fff]", key):
            if key in lowered:
                return True
        elif re.search(rf"(?<![a-z0-9]){re.escape(key)}(?![a-z0-9])", lowered):
            return True
    return False


def _confidence(
    constraints: list[ExtractedConstraint],
    materials: list[MaterialReference],
    applications: list[str],
) -> float:
    score = 0.2
    if any(item.name == "wavelength" and item.status == "confirmed" for item in constraints):
        score += 0.25
    if any(item.name == "solver_hint" for item in constraints):
        score += 0.2
    if any(item.status == "confirmed" for item in materials):
        score += 0.2
    if applications:
        score += 0.15
    return round(min(score, 0.95), 2)


def _unique(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value and value not in seen:
            result.append(value)
            seen.add(value)
    return result
