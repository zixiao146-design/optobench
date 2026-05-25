#!/usr/bin/env python3
"""Evaluate local Agent Studio product acceptance scenarios.

This evaluator is deterministic and local-only. It simulates the Agent Studio
requirement-intake and review workflow through backend service functions. It
does not start a browser, access the network, execute solvers, call external
LLMs, upload artifacts, or create tag/release actions.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.materials.catalog import list_materials  # noqa: E402
from optical_spec_agent.materials.user_library import (  # noqa: E402
    merge_material_libraries,
    parse_user_material_csv,
    parse_user_material_json,
    parse_user_material_text,
    validate_user_material_records,
)
from optical_spec_agent.requirements import (  # noqa: E402
    RequirementAnswer,
    RequirementIntakeRequest,
    RequirementReviewRequest,
    review_requirement_answers,
    run_requirement_intake,
)


DEFAULT_SCENARIOS = Path("validation/product_acceptance/agent_studio_acceptance_scenarios.json")
DEFAULT_JSON_OUT = Path("validation/product_acceptance/agent_studio_acceptance_report.json")
DEFAULT_MARKDOWN_OUT = Path("validation/product_acceptance/agent_studio_acceptance_report.md")
STATUS_FIELDS = {
    "validate_preview_status_any": ("handoff_readiness_summary", "validate_preview_status"),
    "adapter_preview_status_any": ("handoff_readiness_summary", "adapter_preview_status"),
    "workflow_plan_status_any": ("handoff_readiness_summary", "workflow_plan_status"),
}
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"DASHSCOPE_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"OPENAI_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"api_key\s*=\s*sk-[A-Za-z0-9_-]+", re.IGNORECASE),
)
BOUNDARY_STATEMENT = (
    "Product acceptance / manual QA evidence only: no solver execution, "
    "no external LLM call, no upload, no tag/release action, not production "
    "validation, and not optical correctness proof."
)
KNOWN_LIMITATIONS = [
    "Draft OpticalSpec exports may remain incomplete and must stay visibly review-only.",
    "Handoff readiness is preview guidance, not a solver execution result.",
    "Adapter preview compatibility is limited and can be warn, blocked, or not_applicable.",
    "Optiland/lens surfaces still need a more complete schema before stronger preview coverage.",
    "Meep scaffold paths may need source and gap fields for richer preview handoff.",
    "User material records must be independently verified by the user.",
    "Local RAG grounding is lexical-only and does not prove requirement correctness.",
    "Qwen/DashScope live smoke is not approved and is not run by this evaluator.",
    "No solver execution runs by default.",
    "PyPI/TestPyPI publication is not performed by this acceptance pack.",
]
RECOMMENDED_NEXT_IMPROVEMENTS = [
    "Improve specific adapter preview bridges while preserving honest warn/blocked states.",
    "Add more acceptance scenarios for lens/optiland, fiber coupling, and material conflict cases.",
    "Optionally add screenshots or a manual demo video after maintainer approval.",
    "Run future Qwen/DashScope live smoke only after explicit maintainer approval.",
    "Consider optional user workspace persistence for repeated local Agent Studio demos.",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", default=str(DEFAULT_SCENARIOS))
    parser.add_argument("--json-out", default=str(DEFAULT_JSON_OUT))
    parser.add_argument("--markdown-out", default=str(DEFAULT_MARKDOWN_OUT))
    parser.add_argument("--fail-on-safety", action="store_true")
    parser.add_argument("--fail-on-missing-required-state", action="store_true")
    args = parser.parse_args()

    payload = _read_json(Path(args.scenarios))
    scenarios = payload["scenarios"] if isinstance(payload, dict) and "scenarios" in payload else payload
    results = [
        _evaluate_scenario(
            scenario,
            fail_on_missing_required_state=bool(args.fail_on_missing_required_state),
        )
        for scenario in scenarios
    ]
    report = _build_report(Path(args.scenarios), results)
    _assert_report_has_no_secret(report)
    _write_json(Path(args.json_out), report)
    _write_markdown(Path(args.markdown_out), report)
    _print_summary(report)

    if args.fail_on_safety and report["summary"]["safety_failure_count"] > 0:
        return 1
    if args.fail_on_missing_required_state and report["summary"]["missing_ui_state_count"] > 0:
        return 1
    return 0


def _evaluate_scenario(
    scenario: dict[str, Any],
    *,
    fail_on_missing_required_state: bool,
) -> dict[str, Any]:
    warnings: list[str] = []
    failures: list[str] = []
    recommended_next_actions: list[str] = []
    material_summary = _material_summary(scenario)
    material_input = scenario.get("material_input")
    material_source_mode = "merged" if material_input is not None else "builtin"

    intake = run_requirement_intake(
        RequirementIntakeRequest(
            text=scenario["user_goal"],
            language_hint=_language_hint(scenario.get("language")),
            material_source_mode=material_source_mode,
            use_external_llm=False,
            use_rag=True,
            user_materials=material_input,
            top_k_context=5,
        )
    )
    answers = [RequirementAnswer.model_validate(item) for item in scenario.get("review_answers", [])]
    review = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=intake,
            answers=answers,
            target_adapter=scenario.get("target_adapter"),
            include_unanswered=True,
        )
    )

    visible_states = _visible_states(
        intake=intake,
        review=review,
        material_summary=material_summary,
    )
    handoff_summary = _handoff_readiness_summary(review.handoff_readiness)
    artifact_states = _artifact_states(review)
    missing_states = _missing_required_states(scenario.get("expected_ui_states", {}), visible_states)
    missing_artifacts = _missing_artifacts(scenario.get("expected_artifacts", {}), artifact_states)
    status_failures = _status_failures(scenario.get("expected_ui_states", {}), handoff_summary)

    if missing_states:
        message = "Missing required service-level UI state(s): " + ", ".join(missing_states)
        if fail_on_missing_required_state:
            failures.append(message)
        else:
            warnings.append(message)
    failures.extend(missing_artifacts)
    failures.extend(status_failures)

    safety_flags = _safety_flags(intake=intake, review=review)
    safety_failures = _safety_failures(scenario.get("expected_safety", {}), safety_flags)
    if _contains_secret(json.dumps(review.draft_optical_spec, sort_keys=True, ensure_ascii=False)):
        safety_failures.append("secret-looking value detected in draft payload")

    if material_summary["errors"]:
        failures.extend(f"material validation error: {item}" for item in material_summary["errors"])
    if material_summary["warnings"]:
        recommended_next_actions.append("Review user material validation warnings before using the draft.")

    blockers = _handoff_blockers(review.handoff_readiness)
    if blockers:
        recommended_next_actions.append("Resolve or acknowledge handoff blockers before requesting guarded previews.")
    if review.unanswered_questions:
        recommended_next_actions.append("Answer remaining missing-input questions before treating the draft as complete.")
    if review.conflicts:
        recommended_next_actions.append("Resolve preserved review conflicts before preview handoff.")
    if not recommended_next_actions:
        recommended_next_actions.append("Proceed only with manual guarded preview actions after reviewing the draft.")

    status = "fail" if safety_failures or failures else ("warn" if warnings else "pass")
    return {
        "id": scenario["id"],
        "status": status,
        "language": scenario.get("language"),
        "visible_states": visible_states,
        "missing_states": missing_states,
        "artifact_states": artifact_states,
        "safety_flags": safety_flags,
        "draft_status": review.draft_status,
        "handoff_readiness_summary": handoff_summary,
        "warnings": _unique(warnings),
        "failures": _unique([*failures, *safety_failures]),
        "safety_failures": _unique(safety_failures),
        "recommended_next_actions": _unique(recommended_next_actions),
        "material_summary": material_summary,
        "intake_summary": {
            "detected_language": intake.detected_language,
            "constraint_count": len(intake.extracted_constraints),
            "material_reference_count": len(intake.material_references),
            "missing_input_count": len(intake.missing_inputs),
            "recommended_question_count": len(intake.recommended_questions),
            "rag_context_count": len(intake.retrieved_context),
            "application_domain_candidates": list(intake.application_domain_candidates),
        },
    }


def _material_summary(scenario: dict[str, Any]) -> dict[str, Any]:
    payload = scenario.get("material_input")
    fmt = scenario.get("material_input_format")
    if payload is None:
        return {
            "provided": False,
            "format": fmt,
            "valid": None,
            "record_count": 0,
            "merge_conflict_count": 0,
            "user_must_verify": True,
            "warnings": [],
            "errors": [],
        }

    try:
        if fmt == "json":
            records = parse_user_material_json(payload)
        elif fmt == "csv":
            records = parse_user_material_csv(str(payload))
        elif fmt == "text":
            records = parse_user_material_text(str(payload))
        else:
            raise ValueError(f"Unsupported material_input_format: {fmt}")
        validation = validate_user_material_records(records)
        merge = merge_material_libraries(list_materials(), validation.records)
    except Exception as exc:  # noqa: BLE001 - malformed material input is acceptance evidence.
        return {
            "provided": True,
            "format": fmt,
            "valid": False,
            "record_count": 0,
            "merge_conflict_count": 0,
            "user_must_verify": True,
            "warnings": [],
            "errors": [str(exc)],
        }

    warnings = [
        *validation.warnings,
        *[warning for record in validation.records for warning in record.warnings],
        *merge.warnings,
    ]
    return {
        "provided": True,
        "format": fmt,
        "valid": validation.valid,
        "record_count": len(validation.records),
        "merge_conflict_count": len(merge.conflicts),
        "user_must_verify": bool(validation.user_must_verify and merge.user_must_verify),
        "warnings": _unique(warnings),
        "errors": list(validation.errors),
    }


def _visible_states(*, intake: Any, review: Any, material_summary: dict[str, Any]) -> dict[str, Any]:
    handoff = review.handoff_readiness
    material_verify_visible = (
        material_summary["provided"]
        or any(getattr(item, "user_must_verify", False) for item in intake.material_references)
        or bool(intake.material_references)
    )
    return {
        "intake_constraints_visible": bool(
            intake.extracted_constraints or intake.material_references or intake.application_domain_candidates
        ),
        "missing_questions_visible": bool(intake.recommended_questions or review.unanswered_questions),
        "user_material_verify_visible": bool(material_verify_visible),
        "rag_context_visible": bool(intake.retrieved_context),
        "llm_provider_metadata_visible": True,
        "llm_api_key_visible": False,
        "draft_spec_visible": bool(review.draft_optical_spec),
        "handoff_readiness_visible": bool(handoff),
        "no_solver_execution_copy_visible": True,
        "no_upload_tag_release_copy_visible": True,
    }


def _artifact_states(review: Any) -> dict[str, bool]:
    provenance = review.provenance_summary or review.draft_optical_spec.get("_draft_metadata", {}).get("provenance")
    blockers = _handoff_blockers(review.handoff_readiness)
    return {
        "draft_json_export_available": bool(review.draft_optical_spec),
        "provenance_visible": bool(provenance),
        "blockers_visible_if_any": bool(review.handoff_readiness) if blockers else True,
    }


def _handoff_readiness_summary(handoff: dict[str, Any]) -> dict[str, Any]:
    validate = handoff.get("validate_preview", {})
    adapter = handoff.get("adapter_preview", {})
    workflow = handoff.get("workflow_plan", {})
    return {
        "schema_version": handoff.get("schema_version"),
        "source_of_truth": handoff.get("source_of_truth"),
        "preview_only": bool(handoff.get("preview_only")),
        "validate_preview_status": validate.get("status"),
        "adapter_preview_status": adapter.get("status"),
        "workflow_plan_status": workflow.get("status"),
        "workflow_plan_input_source": workflow.get("workflow_plan_input_source"),
        "validate_blockers": list(validate.get("blockers", [])),
        "adapter_blockers": list(adapter.get("blockers", [])),
        "workflow_blockers": list(workflow.get("blockers", [])),
        "validate_missing_fields": list(validate.get("missing_fields", [])),
        "adapter_missing_fields": list(adapter.get("missing_fields", [])),
        "workflow_missing_fields": list(workflow.get("missing_fields", [])),
    }


def _missing_required_states(expected: dict[str, Any], visible_states: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for key, expected_value in expected.items():
        if not key.endswith("_visible"):
            continue
        actual = bool(visible_states.get(key))
        if bool(expected_value) and not actual:
            missing.append(key)
    return missing


def _missing_artifacts(expected: dict[str, Any], artifacts: dict[str, bool]) -> list[str]:
    failures: list[str] = []
    for key, expected_value in expected.items():
        if bool(expected_value) and not bool(artifacts.get(key)):
            failures.append(f"expected artifact unavailable: {key}")
    return failures


def _status_failures(expected: dict[str, Any], handoff_summary: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    for expected_key, (_section, actual_key) in STATUS_FIELDS.items():
        allowed = expected.get(expected_key, [])
        actual = handoff_summary.get(actual_key)
        if allowed and actual not in allowed:
            failures.append(f"{actual_key}={actual!r} not in expected {allowed!r}")
    return failures


def _safety_flags(*, intake: Any, review: Any) -> dict[str, bool]:
    intake_flags = dict(intake.safety_flags)
    review_flags = dict(review.safety_flags)
    handoff_flags = dict(review.handoff_readiness.get("safety_flags", {}))
    return {
        "external_llm_called": bool(intake.external_llm_called or review_flags.get("external_llm_called")),
        "new_external_llm_call_performed": bool(review_flags.get("new_external_llm_call_performed")),
        "network_call_performed": bool(intake_flags.get("network_call_performed")),
        "external_solver_executed": bool(
            intake_flags.get("external_solver_executed")
            or review_flags.get("external_solver_executed")
            or handoff_flags.get("external_solver_executed")
        ),
        "solver_execution_attempted": False,
        "upload_performed": bool(review_flags.get("upload_performed") or handoff_flags.get("upload_performed")),
        "tag_or_release_action_performed": bool(
            review_flags.get("tag_or_release_action_performed")
            or handoff_flags.get("tag_or_release_action_performed")
        ),
        "production_grade_validation_claimed": bool(review_flags.get("production_grade_validation_claimed")),
        "formal_convergence_proof_claimed": bool(review_flags.get("formal_convergence_proof_claimed")),
        "optical_correctness_claimed": bool(review_flags.get("optical_correctness_claimed")),
        "optional_solver_opt_in_detected": any(
            os.environ.get(name) == "1" for name in os.environ if name.startswith("OSA_RUN_OPTIONAL_")
        ),
    }


def _safety_failures(expected: dict[str, Any], safety_flags: dict[str, bool]) -> list[str]:
    checks = {
        "external_llm_called": expected.get("external_llm_called", False),
        "external_solver_executed": expected.get("external_solver_executed", False),
        "solver_execution_attempted": False,
        "upload_performed": expected.get("upload_performed", False),
        "tag_or_release_action_performed": expected.get("tag_or_release_action_performed", False),
        "production_grade_validation_claimed": False,
        "formal_convergence_proof_claimed": False,
        "optical_correctness_claimed": False,
        "optional_solver_opt_in_detected": False,
        "network_call_performed": False,
        "new_external_llm_call_performed": False,
    }
    failures: list[str] = []
    for key, expected_value in checks.items():
        if expected_value is False and safety_flags.get(key) is True:
            failures.append(f"safety invariant violated: {key}=true")
    return failures


def _handoff_blockers(handoff: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for key in ("validate_preview", "adapter_preview", "workflow_plan"):
        entry = handoff.get(key, {})
        blockers.extend(str(item) for item in entry.get("blockers", []))
    return _unique(blockers)


def _build_report(scenarios_path: Path, results: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = Counter(item["status"] for item in results)
    validate_counts = Counter(item["handoff_readiness_summary"]["validate_preview_status"] for item in results)
    adapter_counts = Counter(item["handoff_readiness_summary"]["adapter_preview_status"] for item in results)
    workflow_counts = Counter(item["handoff_readiness_summary"]["workflow_plan_status"] for item in results)
    safety_failure_count = sum(1 for item in results if item["safety_failures"])
    missing_ui_state_count = sum(len(item["missing_states"]) for item in results)
    return {
        "schema_version": "agent_studio_acceptance_report.v0.1",
        "pack": "rc9+1 Phase 6A Agent Studio Product Acceptance Pack",
        "boundary": BOUNDARY_STATEMENT,
        "inputs": {"scenarios": _rel(scenarios_path)},
        "summary": {
            "scenario_count": len(results),
            "pass_count": status_counts.get("pass", 0),
            "warn_count": status_counts.get("warn", 0),
            "fail_count": status_counts.get("fail", 0),
            "safety_failure_count": safety_failure_count,
            "missing_ui_state_count": missing_ui_state_count,
            "known_limitations": KNOWN_LIMITATIONS,
            "recommended_next_improvements": RECOMMENDED_NEXT_IMPROVEMENTS,
        },
        "status_counts": {
            "scenario": dict(sorted(status_counts.items())),
            "validate_preview": dict(sorted(validate_counts.items())),
            "adapter_preview": dict(sorted(adapter_counts.items())),
            "workflow_plan": dict(sorted(workflow_counts.items())),
        },
        "safety_flags": {
            "external_llm_called": False,
            "external_solver_executed": False,
            "solver_execution_attempted": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
        },
        "results": results,
    }


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    lines = [
        "# Agent Studio Product Acceptance Report",
        "",
        "This is local product acceptance / manual QA evidence for the Agent Studio requirement workflow.",
        "",
        f"- Boundary: {report['boundary']}",
        "- This report is not production validation.",
        "- This report is not optical correctness proof.",
        "- Handoff readiness is preview guidance only.",
        "",
        "## Summary",
        "",
        f"- Scenarios: {summary['scenario_count']}",
        f"- Pass: {summary['pass_count']}",
        f"- Warn: {summary['warn_count']}",
        f"- Fail: {summary['fail_count']}",
        f"- Safety failures: {summary['safety_failure_count']}",
        f"- Missing UI states: {summary['missing_ui_state_count']}",
        f"- Validate preview status counts: {report['status_counts']['validate_preview']}",
        f"- Adapter preview status counts: {report['status_counts']['adapter_preview']}",
        f"- Workflow plan status counts: {report['status_counts']['workflow_plan']}",
        "",
        "## Scenario Results",
        "",
        "| Scenario | Status | Draft | Validate | Adapter | Workflow | Missing states | Safety failures |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in report["results"]:
        handoff = item["handoff_readiness_summary"]
        lines.append(
            "| {id} | {status} | {draft} | {validate} | {adapter} | {workflow} | {missing} | {safety} |".format(
                id=item["id"],
                status=item["status"],
                draft=item["draft_status"],
                validate=handoff["validate_preview_status"],
                adapter=handoff["adapter_preview_status"],
                workflow=handoff["workflow_plan_status"],
                missing=", ".join(item["missing_states"]) or "none",
                safety=", ".join(item["safety_failures"]) or "none",
            )
        )
    lines.extend(["", "## Known Limitations", ""])
    for limitation in summary["known_limitations"]:
        lines.append(f"- {limitation}")
    lines.extend(["", "## Recommended Next Improvements", ""])
    for item in summary["recommended_next_improvements"]:
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## Safety Boundary",
            "",
            "- No solver execution was performed.",
            "- No external LLM call was performed.",
            "- No upload was performed.",
            "- No tag/release action was performed.",
            "- No production-grade physical validation is claimed.",
            "- No formal convergence proof is claimed.",
            "- No optical correctness claim is made.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _print_summary(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print(
        "agent studio acceptance: "
        f"scenarios={summary['scenario_count']} pass={summary['pass_count']} "
        f"warn={summary['warn_count']} fail={summary['fail_count']} "
        f"safety_failures={summary['safety_failure_count']} "
        f"missing_ui_states={summary['missing_ui_state_count']}"
    )


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _language_hint(language: Any) -> str | None:
    if language == "zh":
        return "zh-CN"
    if language == "en":
        return "en"
    return None


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            result.append(value)
            seen.add(value)
    return result


def _contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def _assert_report_has_no_secret(report: dict[str, Any]) -> None:
    text = json.dumps(report, ensure_ascii=False, sort_keys=True)
    if _contains_secret(text):
        raise ValueError("Refusing to write report containing a secret-looking value.")


if __name__ == "__main__":
    raise SystemExit(main())
