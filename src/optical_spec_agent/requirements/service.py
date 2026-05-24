"""Requirement intake service for local preview workflows."""

from __future__ import annotations

import re
import os
from typing import Any

from optical_spec_agent.llm.audit import LLMCallAuditRecord
from optical_spec_agent.llm.prompting import (
    LLMPromptBundle,
    LLMPromptContext,
    PROMPT_POLICY_VERSION,
    build_requirement_intake_prompt_bundle,
)
from optical_spec_agent.llm.providers import (
    BaseExternalLLMProvider,
    ExternalLLMConfig,
    ExternalLLMResult,
    MockOpenAICompatibleProvider,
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
    ("waveguide", ("waveguide", "guided mode", "mode solver", "波导", "导模")),
    (
        "thin_film",
        (
            "thin film",
            "coating",
            "ar coating",
            "anti-reflection",
            "antireflection",
            "transparent electrode",
            "film stack",
            "薄膜",
            "增透膜",
            "抗反射",
            "透明电极",
        ),
    ),
    (
        "fiber_coupling",
        (
            "fiber coupling",
            "grating coupler",
            "mode overlap",
            "光纤耦合",
            "光栅耦合器",
            "模式重叠",
        ),
    ),
    ("polarization", ("polarization", "jones", "retarder", "waveplate", "偏振", "波片")),
    (
        "plasmonics",
        (
            "plasmon",
            "plasmonics",
            "nanoparticle",
            "nanoantenna",
            "nanowire",
            "antenna",
            "金纳米",
            "等离激元",
            "纳米颗粒",
            "纳米天线",
            "纳米线",
        ),
    ),
    ("photonic_crystal", ("photonic crystal", "band diagram", "mpb", "光子晶体", "能带")),
    (
        "lens",
        (
            "lens",
            "ray tracing",
            "optiland",
            "gaussian beam",
            "beam focus",
            "beam waist",
            "透镜",
            "光线追迹",
            "高斯光束",
            "腰斑",
            "聚焦",
        ),
    ),
    ("metasurface", ("metasurface", "metalens", "超表面", "超透镜")),
)

SOLVER_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("meep", ("meep", "fdtd", "finite-difference time-domain", "时域有限差分")),
    ("mpb", ("mpb", "band structure", "band diagram", "eigenmode", "能带")),
    ("gmsh", ("gmsh", "mesh", "网格")),
    ("elmer", ("elmer", "fem", "finite element", "有限元")),
    ("optiland", ("optiland", "ray tracing", "光线追迹")),
)

MATERIAL_ALIASES: dict[str, tuple[str, ...]] = {
    "Si": ("si", "silicon", "硅"),
    "SiO2": ("sio2", "silica", "silicon dioxide", "fused silica", "quartz", "二氧化硅", "氧化硅", "石英", "熔融石英"),
    "si3n4": ("si3n4", "silicon nitride", "氮化硅"),
    "al2o3": ("al2o3", "alumina", "aluminum oxide", "氧化铝"),
    "ito": ("ito", "indium tin oxide", "氧化铟锡", "透明电极"),
    "gaas": ("gaas", "gallium arsenide", "砷化镓"),
    "Au": ("au", "gold", "金"),
    "Ag": ("ag", "silver", "银"),
    "TiO2": ("tio2", "titania", "titanium dioxide", "二氧化钛"),
    "glass_bk7_preview": ("bk7", "n-bk7", "bk7 glass", "borosilicate", "硼硅酸盐"),
    "glass_fused_silica_preview": ("fused silica glass", "uvfs", "熔融石英玻璃"),
    "glass": ("glass", "玻璃"),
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
    detected_language = _detect_language(text) if request.language_hint in {None, "auto"} else request.language_hint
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
    missing_inputs = _missing_inputs(text, constraints, materials, application_candidates)
    questions = _recommended_questions(missing_inputs, detected_language)
    retrieved_context: list[dict[str, Any]] = []
    if request.use_rag:
        index = rag_index or LocalRagIndex(build_default_rag_documents())
        retrieved_context = [
            item.model_dump()
            for item in index.search(text, top_k=request.top_k_context)
        ]

    llm_result, prompt_bundle, llm_audit = _maybe_run_llm(
        request=request,
        constraints=constraints,
        materials=materials,
        user_records=user_records,
        detected_language=detected_language,
        retrieved_context=retrieved_context,
        missing_inputs=missing_inputs,
        recommended_questions=questions,
        provider=llm_provider,
    )
    llm_suggestions = _llm_suggestions(llm_result)

    conflicts = list(material_conflicts)
    if llm_result.called and llm_result.content:
        conflicts.extend(_detect_llm_conflicts(llm_result.content, constraints))

    warnings = [*material_warnings, *llm_result.warnings, *llm_audit.warnings]
    if prompt_bundle:
        warnings.extend(prompt_bundle.warnings)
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
        prompt_policy_version=PROMPT_POLICY_VERSION,
        llm_call_audit=llm_audit.model_dump(mode="json"),
        redacted_prompt_preview=prompt_bundle.redacted_prompt_preview if prompt_bundle else None,
        llm_suggestions=llm_suggestions,
        conflicts=conflicts,
        safety_flags={
            "external_llm_called": llm_result.called,
            "network_call_performed": llm_result.network_call_performed,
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
    for custom_name in _inline_custom_material_names(text):
        key = custom_name.lower()
        if key not in seen:
            references.append(
                MaterialReference(
                    name=custom_name,
                    source="unknown",
                    status="confirmed",
                    provenance="deterministic_inline_user_material_phrase",
                    user_must_verify=True,
                    note="Inline custom material mention is preview/design-assist only and must be verified by the user.",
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
    text: str,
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
    if applications and not _contains_any(text, ("width", "thickness", "radius", "diameter", "period", "aperture", "尺寸", "几何", "半径", "周期", "孔径", "厚度")):
        missing.append("geometry_or_dimensions")
    if _contains_any(text, ("boundary", "边界")):
        missing.append("boundary_conditions")
    if _contains_any(text, ("source", "pulse", "光源", "脉冲")):
        missing.append("source_type_or_pulse")
    if _contains_any(text, ("mesh", "resolution", "网格", "分辨率")):
        missing.append("mesh_or_resolution")
    if _contains_any(text, ("optical constants", "n,k", "nk", "折射率", "消光系数")):
        missing.append("material_optical_constants")
    return _unique(missing)


def _recommended_questions(missing_inputs: list[str], language: str) -> list[str]:
    zh = language.startswith("zh")
    templates = {
        "wavelength_range": "请提供工作波长或扫描范围。" if zh else "What wavelength or sweep range should be used?",
        "material_system": "请确认核心材料、包层/基底和环境介质。" if zh else "Which core, cladding/substrate, and ambient materials should be used?",
        "solver_or_method": "请确认希望使用的求解方法或软件。" if zh else "Which solver or numerical method should be used?",
        "application_domain": "请确认应用场景，例如波导、薄膜、超表面或透镜。" if zh else "What is the application domain, such as waveguide, thin film, metasurface, or lens?",
        "output_observable_or_monitor": "请说明需要输出的观测量或监视器。" if zh else "Which observables or monitors should be reported?",
        "geometry_or_dimensions": "请确认关键几何尺寸，例如宽度、厚度、半径、周期或孔径。" if zh else "Which geometry dimensions should be used, such as width, thickness, radius, period, or aperture?",
        "boundary_conditions": "请确认边界条件或仿真区域设置。" if zh else "Which boundary conditions or simulation-domain settings should be used?",
        "source_type_or_pulse": "请确认光源类型、脉冲或入射条件。" if zh else "Which source type, pulse, or incidence settings should be used?",
        "mesh_or_resolution": "请确认网格或分辨率要求。" if zh else "Which mesh or resolution requirements should be used?",
        "material_optical_constants": "请确认材料光学常数 n/k 及其适用波段。" if zh else "Which material optical constants n/k and validity wavelength band should be used?",
    }
    return [templates[item] for item in missing_inputs if item in templates]


def _maybe_run_llm(
    *,
    request: RequirementIntakeRequest,
    constraints: list[ExtractedConstraint],
    materials: list[MaterialReference],
    user_records: list[UserMaterialRecord],
    detected_language: str,
    retrieved_context: list[dict[str, Any]],
    missing_inputs: list[str],
    recommended_questions: list[str],
    provider: BaseExternalLLMProvider | None,
) -> tuple[ExternalLLMResult, LLMPromptBundle | None, LLMCallAuditRecord]:
    if not request.use_external_llm:
        audit = LLMCallAuditRecord(
            provider="none",
            enabled_requested=False,
            environment_gate_enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
            called=False,
            blocked_reason="not_requested",
            prompt_policy_version=PROMPT_POLICY_VERSION,
            output_status="not_called",
        )
        return ExternalLLMResult(provider="none", called=False), None, audit

    prompt_context = LLMPromptContext(
        original_text=request.text,
        detected_language=detected_language,
        deterministic_constraints=[item.model_dump(mode="json") for item in constraints],
        material_references=[item.model_dump(mode="json") for item in materials],
        retrieved_context=retrieved_context,
        missing_inputs=missing_inputs,
        recommended_questions=recommended_questions,
        safety_flags={
            "external_solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
        },
        include_user_material_details=request.include_user_material_details_for_llm,
        user_material_details=[item.model_dump(mode="json") for item in user_records],
    )
    prompt_bundle = build_requirement_intake_prompt_bundle(prompt_context)
    if provider is not None:
        llm = provider
    elif request.llm_provider == "mock_openai_compatible":
        llm = MockOpenAICompatibleProvider(
            ExternalLLMConfig(
                provider="mock_openai_compatible",
                model="mock-qwen-compatible-preview",
                enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
            )
        )
    else:
        llm = build_external_llm_provider_from_env()

    llm_result = llm.generate(
        f"{prompt_bundle.system_prompt}\n\n{prompt_bundle.redacted_user_prompt}"
    )
    config = getattr(llm, "config", None)
    api_key_env = getattr(config, "api_key_env", None)
    blocked_reason = _blocked_reason(llm_result)
    output_status = (
        "mocked"
        if llm_result.called and llm_result.provider == "mock_openai_compatible"
        else ("proposed" if llm_result.called else ("failed" if "error" in " ".join(llm_result.warnings).lower() else "not_called"))
    )
    audit = LLMCallAuditRecord(
        provider=llm_result.provider,
        model=llm_result.model,
        enabled_requested=True,
        environment_gate_enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
        api_key_env_present=bool(api_key_env and os.getenv(str(api_key_env))),
        called=llm_result.called,
        blocked_reason=blocked_reason,
        prompt_policy_version=prompt_bundle.prompt_policy_version,
        redacted_prompt_preview=prompt_bundle.redacted_prompt_preview,
        retrieved_context_sources=prompt_bundle.included_context_sources,
        user_material_details_included=request.include_user_material_details_for_llm,
        warnings=[*prompt_bundle.warnings, *llm_result.warnings],
        output_status=output_status,  # type: ignore[arg-type]
        network_call_performed=llm_result.network_call_performed,
    )
    return llm_result, prompt_bundle, audit


def _blocked_reason(result: ExternalLLMResult) -> str | None:
    if result.called:
        return None
    joined = " ".join(result.warnings)
    if "OSA_ENABLE_EXTERNAL_LLM=1" in joined:
        return "environment_gate_disabled"
    if "api_key_env" in joined or "API_KEY" in joined or "DASHSCOPE_API_KEY" in joined:
        return "api_key_env_missing"
    if "transport is not configured" in joined:
        return "transport_not_configured"
    if "error" in joined.lower():
        return "provider_error"
    return "not_called"


def _llm_suggestions(result: ExternalLLMResult) -> list[dict[str, Any]]:
    if not result.content:
        return []
    source = "external_llm_mock" if result.provider == "mock_openai_compatible" else "external_llm_provider"
    return [
        {
            "status": "proposed",
            "source": source,
            "confirmed": False,
            "content": result.content,
            "provider": result.provider,
            "model": result.model,
            "network_call_performed": result.network_call_performed,
        }
    ]


def _detect_llm_conflicts(content: str, constraints: list[ExtractedConstraint]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    deterministic_wavelengths = {
        str(int(item.value)) if isinstance(item.value, float) and item.value.is_integer() else str(item.value)
        for item in constraints
        if item.name == "wavelength" and item.value is not None
    }
    llm_wavelengths = {
        str(int(value)) if float(value).is_integer() else str(float(value))
        for value, _unit in _wavelengths_nm(content)
    }
    if deterministic_wavelengths and llm_wavelengths and not llm_wavelengths <= deterministic_wavelengths:
        conflicts.append(
            {
                "type": "llm_draft_mismatch",
                "field": "wavelength",
                "deterministic_values": sorted(deterministic_wavelengths),
                "llm_values": sorted(llm_wavelengths),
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


def _inline_custom_material_names(text: str) -> list[str]:
    """Return explicitly named custom materials without promoting them to builtin data."""

    names: list[str] = []
    patterns = (
        r"\b(?:pasted|user|custom)?\s*material\s+(?:called|named)\s+(?P<name>[A-Z][A-Za-z0-9_-]{2,})",
        r"\bmaterial\s+(?P<name>Custom[A-Za-z0-9_-]{2,})\b",
        r"(?:用户)?(?:粘贴)?材料(?P<name>[A-Z][A-Za-z0-9_-]{2,})",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            name = match.group("name").strip(".,;:，。；：")
            if name and not _contains_any(name, [alias for names in MATERIAL_ALIASES.values() for alias in names]):
                names.append(name)
    return _unique(names)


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
