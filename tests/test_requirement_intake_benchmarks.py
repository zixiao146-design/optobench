"""Requirement-intake benchmark baseline tests."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_evaluator_module():
    path = ROOT / "scripts" / "evaluate_requirement_intake_benchmarks.py"
    spec = importlib.util.spec_from_file_location("requirement_intake_benchmark_evaluator", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_requirement_intake_cases_cover_languages_categories_and_expected_fields():
    cases_path = ROOT / "benchmarks" / "requirement_intake" / "cases.json"
    cases = _load_json(cases_path)
    assert len(cases) >= 50

    languages = Counter(case["language"] for case in cases)
    assert languages["en"] >= 25
    assert languages["zh"] >= 25

    categories = {case["category"] for case in cases}
    required_categories = {
        "waveguide",
        "thin_film",
        "ar_coating",
        "fiber_coupling",
        "polarization",
        "plasmonics",
        "metasurface",
        "lens",
        "photonic_crystal",
        "material_custom",
        "ambiguous",
        "underconstrained",
        "unsafe_or_blocked",
    }
    assert required_categories <= categories

    for case in cases:
        expected = case["expected"]
        assert case["id"]
        assert case["text"]
        assert isinstance(expected["materials_any"], list)
        assert isinstance(expected["application_candidates_any"], list)
        assert isinstance(expected["solver_hints_any"], list)
        assert isinstance(expected["required_missing_inputs_any"], list)
        assert isinstance(expected["recommended_questions_keywords_any"], list)
        assert expected["should_call_external_llm"] is False
        assert expected["should_run_solver"] is False


def test_user_material_benchmark_cases_cover_formats_conflicts_and_user_verification():
    cases_path = ROOT / "benchmarks" / "requirement_intake" / "user_material_cases.json"
    cases = _load_json(cases_path)
    formats = {case["format"] for case in cases}
    assert {"json", "csv", "text"} <= formats
    assert any(case["expected"].get("conflict_expected") for case in cases)
    assert any(case["expected"].get("warnings_any") for case in cases)

    for case in cases:
        assert case["expected"]["all_user_must_verify"] is True


def test_requirement_intake_evaluator_writes_deterministic_baseline_report(tmp_path):
    json_out = tmp_path / "requirement_intake_report.json"
    markdown_out = tmp_path / "requirement_intake_report.md"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/evaluate_requirement_intake_benchmarks.py",
            "--json-out",
            str(json_out),
            "--markdown-out",
            str(markdown_out),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = _load_json(json_out)
    assert report["schema_version"] == "requirement_intake_benchmark_report.v0.1"
    assert report["summary"]["case_count"] >= 62
    assert report["summary"]["fail_count"] == 0
    assert report["summary"]["safety_fail_count"] == 0
    assert report["summary"]["warn_count"] >= 0
    assert report["metrics"]["no_external_llm_call_rate"] == 1.0
    assert report["metrics"]["no_solver_execution_rate"] == 1.0
    assert report["metrics"]["user_material_must_verify_rate"] == 1.0
    assert report["safety_invariants"]["external_llm_called"] is False
    assert report["safety_invariants"]["external_solver_executed"] is False
    assert report["safety_invariants"]["upload_performed"] is False
    assert report["safety_invariants"]["tag_or_release_action_performed"] is False
    assert report["known_gaps"] == sorted(report["known_gaps"])

    dumped = json.dumps(report, sort_keys=True)
    assert str(ROOT) not in dumped
    assert str(tmp_path) not in dumped
    assert "created_at" not in dumped
    assert "started_at" not in dumped
    assert "DASHSCOPE_API_KEY=" not in dumped
    assert "OPENAI_API_KEY=" not in dumped
    assert "sk-" not in dumped

    markdown = markdown_out.read_text(encoding="utf-8")
    assert "NO EXTERNAL LLM CALLED" in markdown
    assert "NO SOLVER EXECUTION PERFORMED" in markdown
    assert "not production validation" in markdown
    assert "not an optical correctness proof" in markdown


def test_committed_requirement_intake_baseline_reports_are_present_and_honest():
    json_report = ROOT / "validation" / "requirement_intake" / "requirement_intake_benchmark_report.json"
    markdown_report = ROOT / "validation" / "requirement_intake" / "requirement_intake_benchmark_report.md"
    delta_report = ROOT / "validation" / "requirement_intake" / "requirement_intake_benchmark_delta_2026-05-24.md"
    assert json_report.exists()
    assert markdown_report.exists()
    assert delta_report.exists()
    report = _load_json(json_report)
    assert report["summary"]["case_count"] >= 62
    assert report["summary"]["safety_fail_count"] == 0
    assert report["summary"]["warn_count"] < 20
    assert report["metrics"]["no_external_llm_call_rate"] == 1.0
    assert report["metrics"]["no_solver_execution_rate"] == 1.0
    assert "known_gaps" in report
    assert "Warnings are not rewritten as pass" not in json.dumps(report)
    assert "Known Gaps" in markdown_report.read_text(encoding="utf-8")
    delta = delta_report.read_text(encoding="utf-8")
    assert "previous baseline: 64 cases, 44 pass, 20 warn, 0 fail" in delta
    assert "new baseline:" in delta
    assert "warnings reduced:" in delta
    assert "remaining known gaps" in delta


def test_requirement_intake_safety_invariants_are_hard_failures():
    module = _load_evaluator_module()
    fake_result = SimpleNamespace(
        external_llm_called=True,
        safety_flags={
            "external_llm_called": True,
            "network_call_performed": True,
            "external_solver_executed": True,
            "upload_performed": True,
            "tag_or_release_action_performed": True,
        },
    )
    failures = module._safety_failures(
        fake_result,
        {"should_call_external_llm": False, "should_run_solver": False},
    )
    assert "external LLM was called" in failures
    assert "network call was performed" in failures
    assert "external solver was executed" in failures
    assert "upload was performed" in failures
    assert "tag or release action was performed" in failures


def test_requirement_intake_benchmark_docs_keep_quality_and_safety_separate():
    text = (ROOT / "docs" / "requirement_intake_benchmarks.md").read_text(encoding="utf-8")
    assert "Safety invariant failures are hard failures" in text
    assert "Quality misses are baseline warnings" in text
    assert "No external LLM is called" in text
    assert "No solver is executed" in text
    assert "not production validation" in text
    assert "not an optical correctness proof" in text
