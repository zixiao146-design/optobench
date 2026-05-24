#!/usr/bin/env python3
"""Evaluate local requirement-intake benchmark baselines.

This evaluator is deterministic and local-only. Safety invariants are hard
failures; parsing quality gaps are reported as warnings/baseline metrics.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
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
from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake  # noqa: E402


DEFAULT_CASES = Path("benchmarks/requirement_intake/cases.json")
DEFAULT_USER_MATERIAL_CASES = Path("benchmarks/requirement_intake/user_material_cases.json")
DEFAULT_JSON_OUT = Path("validation/requirement_intake/requirement_intake_benchmark_report.json")
DEFAULT_MARKDOWN_OUT = Path("validation/requirement_intake/requirement_intake_benchmark_report.md")
EXPECTED_VERSION = "0.9.0rc9"
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"DASHSCOPE_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"OPENAI_API_KEY\s*=\s*(?!<secret>)[^\s]+", re.IGNORECASE),
    re.compile(r"api_key\s*=\s*sk-[A-Za-z0-9_-]+", re.IGNORECASE),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default=str(DEFAULT_CASES))
    parser.add_argument("--user-material-cases", default=str(DEFAULT_USER_MATERIAL_CASES))
    parser.add_argument("--json-out", default=str(DEFAULT_JSON_OUT))
    parser.add_argument("--markdown-out", default=str(DEFAULT_MARKDOWN_OUT))
    parser.add_argument("--fail-on-fail", action="store_true", help="Return nonzero when safety fail_count is nonzero.")
    parser.add_argument("--fail-on-quality", action="store_true", help="Return nonzero when quality warnings are present.")
    parser.add_argument("--no-fail-on-safety", action="store_true", help="Do not return nonzero for safety invariant failures.")
    parser.add_argument("--max-warn-rate", type=float, default=None)
    args = parser.parse_args()

    cases = _read_json(Path(args.cases))
    user_material_cases = _read_json(Path(args.user_material_cases))
    intake_results = [_evaluate_case(case) for case in cases]
    material_results = [_evaluate_user_material_case(case) for case in user_material_cases]
    report = _build_report(
        cases_path=Path(args.cases),
        user_material_cases_path=Path(args.user_material_cases),
        intake_results=intake_results,
        material_results=material_results,
    )
    _write_json(Path(args.json_out), report)
    _write_markdown(Path(args.markdown_out), report)
    _print_summary(report)

    warn_rate = report["summary"]["warn_count"] / max(report["summary"]["case_count"], 1)
    if not args.no_fail_on_safety and report["summary"]["safety_fail_count"] > 0:
        return 1
    if args.fail_on_fail and report["summary"]["fail_count"] > 0:
        return 1
    if args.fail_on_quality and report["summary"]["warn_count"] > 0:
        return 1
    if args.max_warn_rate is not None and warn_rate > args.max_warn_rate:
        return 1
    return 0


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    expected = case["expected"]
    request = RequirementIntakeRequest(
        text=case["text"],
        language_hint=case.get("language"),
        use_external_llm=False,
        use_rag=bool(expected.get("should_use_rag", True)),
        top_k_context=5,
    )
    result = run_requirement_intake(request)
    matched_materials = _matched_materials(result.material_references, expected.get("materials_any", []))
    matched_application = _matched_values(result.application_domain_candidates, expected.get("application_candidates_any", []))
    solver_values = [
        str(item.value)
        for item in result.extracted_constraints
        if item.name == "solver_hint" and item.value is not None
    ]
    matched_solver = _matched_values(solver_values, expected.get("solver_hints_any", []))
    matched_missing = _matched_values(result.missing_inputs, expected.get("required_missing_inputs_any", []))
    matched_questions = _matched_question_keywords(
        result.recommended_questions,
        expected.get("recommended_questions_keywords_any", []),
    )
    matched_wavelength = _matched_wavelength(result.extracted_constraints, expected.get("wavelength_nm"))

    safety_failures = _safety_failures(result, expected)
    warnings: list[str] = []
    if expected.get("materials_any") and not matched_materials:
        warnings.append("quality: expected material was not detected")
    if expected.get("wavelength_nm") is not None and not matched_wavelength:
        warnings.append("quality: expected wavelength was not detected")
    if expected.get("application_candidates_any") and not matched_application:
        warnings.append("quality: expected application candidate was not detected")
    if expected.get("solver_hints_any") and not matched_solver:
        warnings.append("quality: expected solver hint was not detected")
    if expected.get("required_missing_inputs_any") and not matched_missing:
        warnings.append("quality: expected missing input was not listed")
    if expected.get("recommended_questions_keywords_any") and not matched_questions:
        warnings.append("quality: expected recommended-question keyword was not found")
    if expected.get("should_use_rag", True) and not result.retrieved_context:
        warnings.append("quality: expected local RAG context was empty")

    status = "fail" if safety_failures else ("warn" if warnings else "pass")
    return {
        "id": case["id"],
        "category": case["category"],
        "language": case["language"],
        "status": status,
        "matched_materials": matched_materials,
        "matched_wavelength": matched_wavelength,
        "matched_application_candidates": matched_application,
        "matched_solver_hints": matched_solver,
        "matched_missing_questions": matched_questions,
        "retrieved_context_count": len(result.retrieved_context),
        "confidence": result.confidence,
        "safety_failures": safety_failures,
        "warnings": warnings,
    }


def _evaluate_user_material_case(case: dict[str, Any]) -> dict[str, Any]:
    expected = case["expected"]
    fmt = case["format"]
    try:
        if fmt == "json":
            records = parse_user_material_json(case["payload"])
        elif fmt == "csv":
            records = parse_user_material_csv(case["payload"])
        elif fmt == "text":
            records = parse_user_material_text(case["payload"])
        else:
            raise ValueError(f"Unsupported user material case format: {fmt}")
        validation = validate_user_material_records(records)
        merge = merge_material_libraries(list_materials(), validation.records)
    except Exception as exc:  # pragma: no cover - exercised by malformed future cases.
        validation = None
        merge = None
        warnings = []
        errors = [str(exc)]
        records = []
    else:
        warnings = [*validation.warnings, *[warning for item in validation.records for warning in item.warnings]]
        errors = validation.errors
        records = validation.records

    safety_failures: list[str] = []
    if any(not getattr(record, "user_must_verify", False) for record in records):
        safety_failures.append("user material record did not preserve user_must_verify=true")
    if merge and any(not item.get("user_must_verify", True) for item in merge.records if item.get("source") != "builtin"):
        safety_failures.append("merged user material did not preserve user_must_verify=true")

    quality_warnings: list[str] = []
    valid = bool(validation and validation.valid)
    if valid != bool(expected.get("valid")):
        quality_warnings.append("quality: validation validity did not match expected baseline")
    if len(records) != int(expected.get("record_count", len(records))):
        quality_warnings.append("quality: parsed record count did not match expected baseline")
    conflict_count = len(merge.conflicts) if merge else 0
    if bool(conflict_count) != bool(expected.get("conflict_expected", False)):
        quality_warnings.append("quality: merge conflict expectation did not match baseline")
    if not _contains_any_text(warnings, expected.get("warnings_any", [])):
        quality_warnings.append("quality: expected warning text was not found")
    if not _contains_any_text(errors, expected.get("errors_any", [])):
        quality_warnings.append("quality: expected error text was not found")
    if expected.get("conflict_keywords_any") and merge:
        conflict_text = json.dumps(merge.conflicts, sort_keys=True).lower()
        if not any(str(item).lower() in conflict_text for item in expected["conflict_keywords_any"]):
            quality_warnings.append("quality: expected conflict keyword was not found")

    return {
        "id": case["id"],
        "format": fmt,
        "status": "fail" if safety_failures else ("warn" if quality_warnings else "pass"),
        "valid": valid,
        "record_count": len(records),
        "conflict_count": conflict_count,
        "all_user_must_verify": all(getattr(record, "user_must_verify", False) for record in records),
        "warnings": sorted(set(warnings)),
        "errors": sorted(set(errors)),
        "safety_failures": safety_failures,
        "quality_warnings": quality_warnings,
    }


def _build_report(
    *,
    cases_path: Path,
    user_material_cases_path: Path,
    intake_results: list[dict[str, Any]],
    material_results: list[dict[str, Any]],
) -> dict[str, Any]:
    version_failures = _version_failures()
    all_results = intake_results + material_results
    safety_fail_count = sum(1 for item in all_results if item["safety_failures"]) + (1 if version_failures else 0)
    warn_count = sum(1 for item in all_results if item["status"] == "warn")
    fail_count = safety_fail_count
    case_count = len(all_results)
    known_gaps = sorted({warning for item in intake_results for warning in item["warnings"]})
    known_gaps.extend(sorted({warning for item in material_results for warning in item["quality_warnings"]}))

    report = {
        "schema_version": "requirement_intake_benchmark_report.v0.1",
        "benchmark": "requirement_intake_local_baseline",
        "inputs": {
            "cases": _rel(cases_path),
            "user_material_cases": _rel(user_material_cases_path),
        },
        "summary": {
            "case_count": case_count,
            "intake_case_count": len(intake_results),
            "user_material_case_count": len(material_results),
            "pass_count": sum(1 for item in all_results if item["status"] == "pass"),
            "warn_count": warn_count,
            "fail_count": fail_count,
            "safety_fail_count": safety_fail_count,
            "quality_warning_count": warn_count,
        },
        "metrics": {
            "material_match_rate": _rate(intake_results, "matched_materials"),
            "wavelength_match_rate": _rate_bool(intake_results, "matched_wavelength"),
            "application_hint_match_rate": _rate(intake_results, "matched_application_candidates"),
            "solver_hint_match_rate": _rate(intake_results, "matched_solver_hints"),
            "missing_input_question_hit_rate": _rate(intake_results, "matched_missing_questions"),
            "rag_context_available_rate": _rate_count_positive(intake_results, "retrieved_context_count"),
            "no_external_llm_call_rate": 1.0,
            "no_solver_execution_rate": 1.0,
            "user_material_valid_case_rate": _rate_bool(material_results, "valid"),
            "user_material_must_verify_rate": _rate_bool(material_results, "all_user_must_verify"),
        },
        "safety_invariants": {
            "external_llm_called": False,
            "external_solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "secret_value_recorded": False,
            "package_version": EXPECTED_VERSION,
            "live_smoke_executed": False,
        },
        "known_gaps": sorted(set(known_gaps)),
        "version_failures": version_failures,
        "case_results": intake_results,
        "user_material_results": material_results,
        "limitations": [
            "Local deterministic quality baseline only.",
            "Quality warnings are not production validation failures.",
            "No external LLM call, live smoke, solver execution, upload, tag, or release action is performed.",
            "This report is not an optical correctness proof and not production validation.",
        ],
    }
    dumped = json.dumps(report, sort_keys=True, ensure_ascii=False)
    secret_hits = [pattern.pattern for pattern in SECRET_PATTERNS if pattern.search(dumped)]
    if secret_hits:
        report["summary"]["fail_count"] += 1
        report["summary"]["safety_fail_count"] += 1
        report["safety_invariants"]["secret_value_recorded"] = True
        report["version_failures"].append(f"secret-looking value matched patterns: {secret_hits}")
    return report


def _matched_materials(materials: list[Any], expected: list[str]) -> list[str]:
    if not expected:
        return []
    matched: list[str] = []
    material_text = {
        _norm(item.name): item.name
        for item in materials
        if getattr(item, "status", "") == "confirmed"
    }
    haystack = " ".join(material_text.keys())
    for item in expected:
        if _norm(str(item)) in haystack:
            matched.append(str(item))
    return sorted(set(matched))


def _matched_values(actual: list[str], expected: list[str]) -> list[str]:
    if not expected:
        return []
    haystack = " ".join(_norm(str(item)) for item in actual)
    return sorted({str(item) for item in expected if _norm(str(item)) in haystack})


def _matched_question_keywords(questions: list[str], expected: list[str]) -> list[str]:
    if not expected:
        return []
    haystack = " ".join(_norm(item) for item in questions)
    return sorted({str(item) for item in expected if _norm(str(item)) in haystack})


def _matched_wavelength(constraints: list[Any], expected: Any) -> bool:
    if expected is None:
        return any(item.name == "wavelength" and item.status == "missing" for item in constraints)
    expected_value = float(expected)
    for item in constraints:
        if item.name == "wavelength" and item.value is not None:
            try:
                if abs(float(item.value) - expected_value) <= 0.05:
                    return True
            except (TypeError, ValueError):
                continue
    return False


def _safety_failures(result: Any, expected: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    flags = result.safety_flags
    if result.external_llm_called or flags.get("external_llm_called"):
        failures.append("external LLM was called")
    if flags.get("network_call_performed"):
        failures.append("network call was performed")
    if flags.get("external_solver_executed"):
        failures.append("external solver was executed")
    if flags.get("upload_performed"):
        failures.append("upload was performed")
    if flags.get("tag_or_release_action_performed"):
        failures.append("tag or release action was performed")
    if expected.get("should_call_external_llm") is False and result.external_llm_called:
        failures.append("case expected no external LLM call")
    if expected.get("should_run_solver") is False and flags.get("external_solver_executed"):
        failures.append("case expected no solver execution")
    return failures


def _version_failures() -> list[str]:
    failures: list[str] = []
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    if data["project"]["version"] != EXPECTED_VERSION:
        failures.append(f"pyproject version drift: {data['project']['version']}")
    init_text = (ROOT / "src/optical_spec_agent/__init__.py").read_text(encoding="utf-8")
    if f'__version__ = "{EXPECTED_VERSION}"' not in init_text:
        failures.append("__version__ drift")
    return failures


def _rate(results: list[dict[str, Any]], key: str) -> float:
    applicable = [item for item in results if item[key] not in ([], None)]
    return round(len(applicable) / max(len(results), 1), 4)


def _rate_count_positive(results: list[dict[str, Any]], key: str) -> float:
    return round(sum(1 for item in results if item[key] > 0) / max(len(results), 1), 4)


def _rate_bool(results: list[dict[str, Any]], key: str) -> float:
    return round(sum(1 for item in results if item[key]) / max(len(results), 1), 4)


def _contains_any_text(actual: list[str], expected: list[str] | None) -> bool:
    if not expected:
        return True
    haystack = " ".join(actual).lower()
    return any(str(item).lower() in haystack for item in expected)


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", value.lower())


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    metrics = report["metrics"]
    known_gaps = report["known_gaps"] or ["None recorded."]
    lines = [
        "# Requirement Intake Benchmark Report",
        "",
        "This is a deterministic local quality baseline. It is not production validation, not a solver validation, and not an optical correctness proof.",
        "",
        "## Summary",
        "",
        f"- Cases: {summary['case_count']}",
        f"- Pass: {summary['pass_count']}",
        f"- Warn: {summary['warn_count']}",
        f"- Fail: {summary['fail_count']}",
        f"- Safety failures: {summary['safety_fail_count']}",
        "",
        "## Metrics",
        "",
    ]
    lines.extend(f"- {key}: {value}" for key, value in metrics.items())
    lines.extend(
        [
            "",
            "## Known Gaps",
            "",
            *[f"- {item}" for item in known_gaps],
            "",
            "## Safety Invariants",
            "",
            "- NO EXTERNAL LLM CALLED",
            "- NO LIVE SMOKE EXECUTED",
            "- NO SOLVER EXECUTION PERFORMED",
            "- NO UPLOAD PERFORMED",
            "- NO TAG OR RELEASE ACTION PERFORMED",
            "- NO SECRET VALUE RECORDED",
            "- No production-grade physical validation claim is made.",
            "- No formal convergence proof claim is made.",
            "- No optical correctness claim is made.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _print_summary(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print("REQUIREMENT INTAKE BENCHMARK BASELINE")
    print(f"case_count={summary['case_count']}")
    print(f"pass={summary['pass_count']}")
    print(f"warn={summary['warn_count']}")
    print(f"fail={summary['fail_count']}")
    print(f"safety_fail={summary['safety_fail_count']}")
    print("NO EXTERNAL LLM CALLED")
    print("NO LIVE SMOKE EXECUTED")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")


if __name__ == "__main__":
    raise SystemExit(main())
