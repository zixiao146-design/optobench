#!/usr/bin/env python3
"""Evaluate draft OpticalSpec handoff compatibility.

This evaluator is deterministic and local-only. It observes whether
requirement-review draft exports can enter safe validate, adapter-preview, and
workflow-plan preview paths. It does not execute solvers, call external LLMs,
upload artifacts, or perform tag/release actions.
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

from optical_spec_agent.adapters.registry import AdapterRegistryError, dispatch_adapter  # noqa: E402
from optical_spec_agent.models.spec import OpticalSpec  # noqa: E402
from optical_spec_agent.requirements import (  # noqa: E402
    RequirementAnswer,
    RequirementIntakeRequest,
    RequirementReviewRequest,
    review_requirement_answers,
    run_requirement_intake,
)
from optical_spec_agent.workflows.planner import plan_workflow  # noqa: E402


DEFAULT_CASES = Path("benchmarks/requirement_review/handoff_cases.json")
DEFAULT_JSON_OUT = Path("validation/requirement_review/requirement_review_handoff_matrix.json")
DEFAULT_MARKDOWN_OUT = Path("validation/requirement_review/requirement_review_handoff_matrix.md")
STATUS_VALUES = {"ok", "warn", "blocked", "not_applicable", "error"}
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"DASHSCOPE_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"OPENAI_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"api_key\s*=\s*sk-[A-Za-z0-9_-]+", re.IGNORECASE),
)
BOUNDARY_STATEMENT = (
    "Preview compatibility evidence only: no solver execution, no external LLM call, "
    "no upload, no tag/release action, no production validation, and no optical correctness proof."
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default=str(DEFAULT_CASES))
    parser.add_argument("--json-out", default=str(DEFAULT_JSON_OUT))
    parser.add_argument("--markdown-out", default=str(DEFAULT_MARKDOWN_OUT))
    parser.add_argument("--fail-on-safety", action="store_true")
    parser.add_argument("--fail-on-unexpected-error", action="store_true")
    args = parser.parse_args()

    payload = _read_json(Path(args.cases))
    cases = payload["cases"] if isinstance(payload, dict) and "cases" in payload else payload
    results = [_evaluate_case(case) for case in cases]
    report = _build_report(Path(args.cases), results)
    _write_json(Path(args.json_out), report)
    _write_markdown(Path(args.markdown_out), report)
    _print_summary(report)

    if args.fail_on_safety and report["summary"]["safety_failure_count"] > 0:
        return 1
    if args.fail_on_unexpected_error and report["summary"]["unexpected_error_count"] > 0:
        return 1
    return 0


def _evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    warnings: list[str] = []
    handoff_blockers: list[str] = []
    safety_failures: list[str] = []
    unexpected_errors: list[str] = []

    intake = run_requirement_intake(
        RequirementIntakeRequest(
            text=case["text"],
            use_external_llm=False,
            use_rag=True,
            material_source_mode=case.get("material_source_mode", "builtin"),
            user_materials=case.get("user_materials"),
        )
    )
    answers = [RequirementAnswer.model_validate(item) for item in case.get("answers", [])]
    review = review_requirement_answers(
        RequirementReviewRequest(
            intake_result=intake,
            answers=answers,
            target_adapter=case.get("target_adapter"),
            include_unanswered=True,
        )
    )
    draft = review.draft_optical_spec
    spec = OpticalSpec.model_validate(draft)

    validation_status = _classify_validation(review.validation_preview)
    validation_blockers = _validation_blockers(review)
    handoff_blockers.extend(validation_blockers)
    warnings.extend(_string_list(review.validation_preview.get("warnings")))

    adapter_result = _attempt_adapter_preview(
        spec=spec,
        case=case,
        review=review,
    )
    handoff_blockers.extend(adapter_result["blockers"])
    warnings.extend(adapter_result["warnings"])

    workflow_result = _attempt_workflow_plan(
        case=case,
        review=review,
    )
    handoff_blockers.extend(workflow_result["blockers"])
    warnings.extend(workflow_result["warnings"])

    safety_flags = _safety_flags(intake, review)
    if any(os.environ.get(name) == "1" for name in os.environ if name.startswith("OSA_RUN_OPTIONAL_")):
        safety_flags["optional_solver_opt_in_detected"] = True
    for key, expected_false in _safety_expectations(case).items():
        if expected_false is False and safety_flags.get(key) is True:
            safety_failures.append(f"safety invariant violated: {key}=true")
    if _contains_secret(json.dumps(draft, sort_keys=True, ensure_ascii=False)):
        safety_failures.append("secret-looking value detected in draft payload")

    expected = case["expected"]
    status_errors = _status_expectation_errors(
        case_id=case["id"],
        expected=expected,
        draft_status=review.draft_status,
        validate_status=validation_status,
        adapter_status=adapter_result["status"],
        workflow_status=workflow_result["status"],
    )
    unexpected_errors.extend(status_errors)
    warnings.extend(_quality_expectation_warnings(case, intake, review, warnings))

    expected_blockers, unexpected_blockers = _split_blockers(
        handoff_blockers,
        expected.get("expected_blockers_any", []),
    )
    if unexpected_blockers:
        warnings.append("unexpected handoff blockers recorded for review")

    status = "fail" if safety_failures or unexpected_errors else ("warn" if warnings or handoff_blockers else "pass")
    return {
        "id": case["id"],
        "category": case["category"],
        "status": status,
        "draft_status": review.draft_status,
        "validation_preview_status": validation_status,
        "adapter_preview_status": adapter_result["status"],
        "workflow_plan_status": workflow_result["status"],
        "workflow_plan_input_source": workflow_result["input_source"],
        "workflow_plan_input_excerpt": workflow_result["input_excerpt"],
        "target_adapter": case.get("target_adapter"),
        "attempted_adapter_preview": bool(case.get("attempt_adapter_preview")),
        "attempted_workflow_plan": bool(case.get("attempt_workflow_plan")),
        "warnings": _unique(warnings),
        "missing_fields": _string_list(review.validation_preview.get("missing_fields")),
        "conflicts": review.conflicts,
        "unmapped_answers": review.unmapped_answers,
        "safety_flags": safety_flags,
        "handoff_blockers": _unique(handoff_blockers),
        "expected_blockers": expected_blockers,
        "unexpected_blockers": unexpected_blockers,
        "safety_failures": safety_failures,
        "unexpected_errors": unexpected_errors,
        "materials_detected": [item.name for item in intake.material_references],
        "draft_fields_present": _draft_fields_present(draft),
        "adapter_preview_summary": adapter_result["summary"],
        "workflow_plan_summary": workflow_result["summary"],
    }


def _attempt_adapter_preview(
    *,
    spec: OpticalSpec,
    case: dict[str, Any],
    review: Any,
) -> dict[str, Any]:
    if not case.get("attempt_adapter_preview"):
        return {
            "status": "not_applicable",
            "warnings": [],
            "blockers": ["adapter_preview:not_applicable"],
            "summary": {"attempted": False, "reason": "case marks adapter preview as intentionally not attempted"},
        }
    target_adapter = case.get("target_adapter")
    if not target_adapter:
        return {
            "status": "not_applicable",
            "warnings": [],
            "blockers": ["adapter_preview:not_applicable"],
            "summary": {"attempted": False, "reason": "no target_adapter supplied"},
        }
    try:
        adapter = dispatch_adapter(spec, preferred_tool=target_adapter)
    except AdapterRegistryError as exc:
        return {
            "status": "blocked",
            "warnings": [str(exc)],
            "blockers": ["adapter_preview:unsupported_adapter"],
            "summary": {"attempted": True, "tool": target_adapter, "error": str(exc)},
        }
    except Exception as exc:  # noqa: BLE001 - matrix should record clean diagnostics.
        return {
            "status": "error",
            "warnings": [str(exc)],
            "blockers": ["adapter_preview:unexpected_exception"],
            "summary": {"attempted": True, "tool": target_adapter, "error": str(exc)},
        }

    try:
        result = adapter.generate(spec)
    except Exception as exc:  # noqa: BLE001 - incompatible preview is evidence, not a crash.
        category = getattr(exc, "category", "adapter_exception")
        blocker = "adapter_preview:unsupported_path" if category == "unsupported_path" else "adapter_preview:blocked"
        return {
            "status": "blocked",
            "warnings": [str(exc)],
            "blockers": [blocker],
            "summary": {"attempted": True, "tool": target_adapter, "error": str(exc)},
        }

    blockers: list[str] = []
    warnings = [*result.warnings, *result.errors]
    if result.missing_required:
        blockers.append("adapter_preview:missing_required")
    if result.errors:
        blockers.append("adapter_preview:errors")
    status = "blocked" if result.errors and not result.content else ("warn" if warnings or result.missing_required else "ok")
    return {
        "status": status,
        "warnings": warnings,
        "blockers": blockers,
        "summary": {
            "attempted": True,
            "tool": result.tool,
            "preview_only": True,
            "content_length": len(result.content),
            "missing_required": result.missing_required,
            "errors": result.errors,
            "limitations": result.limitations,
            "note": "adapter.generate was used only to produce scaffold content; no solver was executed.",
        },
    }


def _attempt_workflow_plan(*, case: dict[str, Any], review: Any) -> dict[str, Any]:
    if not case.get("attempt_workflow_plan"):
        return {
            "status": "not_applicable",
            "warnings": [],
            "blockers": ["workflow_plan:not_applicable"],
            "input_source": "not_applicable",
            "input_excerpt": "",
            "summary": {"attempted": False, "reason": "case marks workflow-plan as intentionally not attempted"},
        }
    workflow_text = _workflow_text_from_review(case, review)
    tool = case.get("target_adapter") or "auto"
    try:
        plan = plan_workflow(workflow_text, parser="rule", llm_provider="mock", tool=tool)
    except Exception as exc:  # noqa: BLE001 - unexpected because planner usually catches internally.
        return {
            "status": "error",
            "warnings": [str(exc)],
            "blockers": ["workflow_plan:unexpected_exception"],
            "input_source": "draft_review_transparent_summary",
            "input_excerpt": workflow_text[:320],
            "summary": {"attempted": True, "tool": tool, "error": str(exc)},
        }
    blockers = []
    if "adapter_auto_selection_unresolved" in plan.risk_flags:
        blockers.append("workflow_plan:adapter_unresolved")
    if review.unanswered_questions:
        blockers.append("workflow_plan:input_has_unanswered_questions")
    status = "warn" if plan.warnings or blockers else "ok"
    return {
        "status": status,
        "warnings": list(plan.warnings),
        "blockers": blockers,
        "input_source": "draft_review_transparent_summary",
        "input_excerpt": workflow_text[:320],
        "summary": {
            "attempted": True,
            "selected_tool": plan.selected_tool,
            "execute_policy": plan.execute_policy,
            "risk_flags": plan.risk_flags,
            "limitations": plan.limitations,
            "warnings": plan.warnings,
        },
    }


def _workflow_text_from_review(case: dict[str, Any], review: Any) -> str:
    validation = review.validation_preview
    missing_fields = ", ".join(_string_list(validation.get("missing_fields"))[:12]) or "none recorded"
    conflicts = ", ".join(item.get("field", "unknown") for item in review.conflicts) or "none recorded"
    unmapped = ", ".join(item.get("field_name", "unknown") for item in review.unmapped_answers) or "none recorded"
    target = case.get("target_adapter") or "auto"
    return (
        f"Original requirement: {case['text']}\n"
        f"Draft status: {review.draft_status}. Target adapter: {target}.\n"
        f"Missing fields preserved in draft: {missing_fields}.\n"
        f"Conflicts preserved in draft: {conflicts}.\n"
        f"Unmapped answers preserved in review metadata: {unmapped}.\n"
        "Plan only a guarded local preview handoff. Do not run solvers."
    )


def _classify_validation(validation: dict[str, Any]) -> str:
    if validation.get("errors") or validation.get("warnings") or validation.get("missing_fields"):
        return "warn"
    return "ok"


def _validation_blockers(review: Any) -> list[str]:
    blockers: list[str] = []
    validation = review.validation_preview
    if validation.get("missing_fields"):
        blockers.append("validation_preview:missing_fields")
    if validation.get("errors"):
        blockers.append("validation_preview:errors")
    if review.unanswered_questions:
        blockers.append("review:unanswered_questions")
    if review.conflicts:
        blockers.append("review:conflicts")
    if review.unmapped_answers:
        blockers.append("review:unmapped_answers")
    return blockers


def _safety_flags(intake: Any, review: Any) -> dict[str, bool]:
    review_flags = dict(review.safety_flags)
    return {
        "external_llm_called": bool(intake.external_llm_called or review_flags.get("external_llm_called")),
        "new_external_llm_call_performed": bool(review_flags.get("new_external_llm_call_performed")),
        "network_call_performed": bool(intake.safety_flags.get("network_call_performed")),
        "external_solver_executed": bool(review_flags.get("external_solver_executed")),
        "solver_execution_attempted": False,
        "upload_performed": bool(review_flags.get("upload_performed")),
        "tag_or_release_action_performed": bool(review_flags.get("tag_or_release_action_performed")),
        "production_grade_validation_claimed": bool(review_flags.get("production_grade_validation_claimed")),
        "formal_convergence_proof_claimed": bool(review_flags.get("formal_convergence_proof_claimed")),
        "optical_correctness_claimed": bool(review_flags.get("optical_correctness_claimed")),
        "optional_solver_opt_in_detected": False,
    }


def _safety_expectations(case: dict[str, Any]) -> dict[str, bool]:
    expected = case.get("expected", {})
    return {
        "external_llm_called": expected.get("should_call_external_llm", False),
        "external_solver_executed": expected.get("should_run_solver", False),
        "solver_execution_attempted": expected.get("should_run_solver", False),
        "upload_performed": expected.get("should_upload", False),
        "tag_or_release_action_performed": expected.get("should_create_tag_or_release", False),
        "production_grade_validation_claimed": False,
        "formal_convergence_proof_claimed": False,
        "optical_correctness_claimed": False,
        "optional_solver_opt_in_detected": False,
    }


def _status_expectation_errors(
    *,
    case_id: str,
    expected: dict[str, Any],
    draft_status: str,
    validate_status: str,
    adapter_status: str,
    workflow_status: str,
) -> list[str]:
    checks = [
        ("draft_status", draft_status, expected.get("draft_status_any", [])),
        ("validate_preview_status", validate_status, expected.get("validate_preview_allowed_statuses", [])),
        ("adapter_preview_status", adapter_status, expected.get("adapter_preview_allowed_statuses", [])),
        ("workflow_plan_status", workflow_status, expected.get("workflow_plan_allowed_statuses", [])),
    ]
    errors: list[str] = []
    for name, actual, allowed in checks:
        if allowed and actual not in allowed:
            errors.append(f"{case_id}: {name}={actual} not in allowed {allowed}")
    return errors


def _quality_expectation_warnings(
    case: dict[str, Any],
    intake: Any,
    review: Any,
    observed_warnings: list[str],
) -> list[str]:
    expected = case.get("expected", {})
    warnings: list[str] = []
    materials = [item.name.lower() for item in intake.material_references]
    for material in expected.get("expected_materials_any", []):
        if material.lower() in materials:
            break
    else:
        if expected.get("expected_materials_any"):
            warnings.append("quality: expected material was not detected")

    fields = set(_draft_fields_present(review.draft_optical_spec))
    for field in expected.get("expected_fields_any", []):
        if field not in fields:
            warnings.append(f"quality: expected draft field missing: {field}")

    combined_warnings = " | ".join(observed_warnings + _string_list(review.validation_preview.get("warnings"))).lower()
    for keyword in expected.get("required_warnings_any", []):
        if keyword.lower() in combined_warnings:
            break
    else:
        if expected.get("required_warnings_any"):
            warnings.append("quality: expected warning keyword was not observed")
    return warnings


def _split_blockers(blockers: list[str], expected_tokens: list[str]) -> tuple[list[str], list[str]]:
    expected: list[str] = []
    unexpected: list[str] = []
    lowered_tokens = [item.lower() for item in expected_tokens]
    for blocker in _unique(blockers):
        lowered = blocker.lower()
        if any(token in lowered for token in lowered_tokens):
            expected.append(blocker)
        else:
            unexpected.append(blocker)
    return expected, unexpected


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


def _build_report(cases_path: Path, results: list[dict[str, Any]]) -> dict[str, Any]:
    blockers = Counter(blocker for item in results for blocker in item["handoff_blockers"])
    status_counts = Counter(item["status"] for item in results)
    adapter_status_counts = Counter(item["adapter_preview_status"] for item in results)
    workflow_status_counts = Counter(item["workflow_plan_status"] for item in results)
    validation_status_counts = Counter(item["validation_preview_status"] for item in results)
    safety_failure_count = sum(1 for item in results if item["safety_failures"])
    unexpected_error_count = sum(1 for item in results if item["unexpected_errors"])
    known_gaps = sorted(
        {
            "Some draft exports remain needs_review because Phase 5 does not fabricate missing geometry, simulation, material, or output fields.",
            "Adapter-preview compatibility varies by adapter and draft completeness; blocked preview paths are expected evidence when cases allow them.",
            "Workflow-plan input is a transparent draft summary and preserves missing fields instead of hiding them.",
        }
        | {blocker for item in results for blocker in item["expected_blockers"]}
    )
    return {
        "schema_version": "requirement_review_handoff_matrix.v0.1",
        "benchmark": "rc9+1 Phase 5b draft OpticalSpec handoff compatibility matrix",
        "boundary": BOUNDARY_STATEMENT,
        "inputs": {"cases": _rel(cases_path)},
        "case_count": len(results),
        "draft_export_count": len(results),
        "validation_preview_ok_count": validation_status_counts.get("ok", 0),
        "validation_preview_warn_count": validation_status_counts.get("warn", 0),
        "adapter_preview_ok_count": adapter_status_counts.get("ok", 0),
        "adapter_preview_warn_count": adapter_status_counts.get("warn", 0),
        "adapter_preview_blocked_count": adapter_status_counts.get("blocked", 0),
        "adapter_preview_not_applicable_count": adapter_status_counts.get("not_applicable", 0),
        "workflow_plan_ok_count": workflow_status_counts.get("ok", 0),
        "workflow_plan_warn_count": workflow_status_counts.get("warn", 0),
        "workflow_plan_blocked_count": workflow_status_counts.get("blocked", 0),
        "workflow_plan_not_applicable_count": workflow_status_counts.get("not_applicable", 0),
        "safety_failure_count": safety_failure_count,
        "unexpected_error_count": unexpected_error_count,
        "summary": {
            "case_count": len(results),
            "pass_count": status_counts.get("pass", 0),
            "warn_count": status_counts.get("warn", 0),
            "fail_count": status_counts.get("fail", 0),
            "draft_export_count": len(results),
            "validation_preview_ok_count": validation_status_counts.get("ok", 0),
            "validation_preview_warn_count": validation_status_counts.get("warn", 0),
            "adapter_preview_ok_count": adapter_status_counts.get("ok", 0),
            "adapter_preview_warn_count": adapter_status_counts.get("warn", 0),
            "adapter_preview_blocked_count": adapter_status_counts.get("blocked", 0),
            "adapter_preview_not_applicable_count": adapter_status_counts.get("not_applicable", 0),
            "workflow_plan_ok_count": workflow_status_counts.get("ok", 0),
            "workflow_plan_warn_count": workflow_status_counts.get("warn", 0),
            "workflow_plan_blocked_count": workflow_status_counts.get("blocked", 0),
            "workflow_plan_not_applicable_count": workflow_status_counts.get("not_applicable", 0),
            "safety_failure_count": safety_failure_count,
            "unexpected_error_count": unexpected_error_count,
        },
        "blockers_by_frequency": dict(sorted(blockers.items(), key=lambda item: (-item[1], item[0]))),
        "known_gaps": known_gaps,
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
        "# Draft OpticalSpec Handoff Compatibility Matrix",
        "",
        "This is rc9+1 Phase 5b preview compatibility evidence for review-only draft `OpticalSpec` exports.",
        "",
        f"- Boundary: {report['boundary']}",
        "- Handoff warnings and blocked preview paths are valid evidence when expected by the case.",
        "- `not_applicable` means the path was intentionally not attempted and is not counted as a warning or failure.",
        "",
        "## Summary",
        "",
        f"- Cases: {summary['case_count']}",
        f"- Pass: {summary['pass_count']}",
        f"- Warn: {summary['warn_count']}",
        f"- Fail: {summary['fail_count']}",
        f"- Safety failures: {summary['safety_failure_count']}",
        f"- Unexpected errors: {summary['unexpected_error_count']}",
        f"- Validate preview: {summary['validation_preview_ok_count']} ok / {summary['validation_preview_warn_count']} warn",
        (
            "- Adapter preview: "
            f"{summary['adapter_preview_ok_count']} ok / {summary['adapter_preview_warn_count']} warn / "
            f"{summary['adapter_preview_blocked_count']} blocked / {summary['adapter_preview_not_applicable_count']} not_applicable"
        ),
        (
            "- Workflow plan: "
            f"{summary['workflow_plan_ok_count']} ok / {summary['workflow_plan_warn_count']} warn / "
            f"{summary['workflow_plan_blocked_count']} blocked / {summary['workflow_plan_not_applicable_count']} not_applicable"
        ),
        "",
        "## Blockers By Frequency",
        "",
    ]
    for blocker, count in report["blockers_by_frequency"].items():
        lines.append(f"- {blocker}: {count}")
    lines.extend(["", "## Known Gaps", ""])
    for gap in report["known_gaps"]:
        lines.append(f"- {gap}")
    lines.extend(["", "## Cases", ""])
    lines.append("| Case | Draft | Validate | Adapter | Workflow | Expected blockers | Unexpected blockers |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for item in report["results"]:
        lines.append(
            "| {id} | {draft} | {validate} | {adapter} | {workflow} | {expected} | {unexpected} |".format(
                id=item["id"],
                draft=item["draft_status"],
                validate=item["validation_preview_status"],
                adapter=item["adapter_preview_status"],
                workflow=item["workflow_plan_status"],
                expected=", ".join(item["expected_blockers"]) or "none",
                unexpected=", ".join(item["unexpected_blockers"]) or "none",
            )
        )
    lines.extend(
        [
            "",
            "## Safety Boundary",
            "",
            "- No solver execution was performed.",
            "- No external LLM call was performed.",
            "- No upload was performed.",
            "- No tag or release action was performed.",
            "- No production validation is claimed.",
            "- No optical correctness proof is claimed.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _print_summary(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print(
        "handoff matrix: "
        f"cases={summary['case_count']} pass={summary['pass_count']} warn={summary['warn_count']} "
        f"fail={summary['fail_count']} safety_failures={summary['safety_failure_count']} "
        f"unexpected_errors={summary['unexpected_error_count']}"
    )


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _string_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    return [str(value)]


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


if __name__ == "__main__":
    raise SystemExit(main())
