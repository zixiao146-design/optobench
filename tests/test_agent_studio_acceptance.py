import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "validation" / "product_acceptance" / "agent_studio_acceptance_scenarios.json"
EVALUATOR = ROOT / "scripts" / "evaluate_agent_studio_acceptance.py"
BASELINE_JSON = ROOT / "validation" / "product_acceptance" / "agent_studio_acceptance_report.json"
BASELINE_MD = ROOT / "validation" / "product_acceptance" / "agent_studio_acceptance_report.md"


def test_agent_studio_acceptance_scenarios_cover_required_workflows():
    payload = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    scenarios = payload["scenarios"]
    ids = {item["id"] for item in scenarios}

    assert len(scenarios) >= 8
    assert {
        "si_waveguide_complete_review",
        "thin_film_ar_review",
        "plasmonics_meep_preview",
        "photonic_crystal_mpb_preview",
        "gmsh_mesh_preview",
        "custom_user_material_review",
        "underconstrained_missing_questions",
        "blocked_or_not_applicable_handoff",
    } <= ids
    assert sum(1 for item in scenarios if item["language"] == "zh") >= 3
    assert any(item.get("material_input") for item in scenarios)
    assert "underconstrained_missing_questions" in ids
    assert any(
        "blocked" in item["expected_ui_states"]["adapter_preview_status_any"]
        or "not_applicable" in item["expected_ui_states"]["adapter_preview_status_any"]
        for item in scenarios
    )

    required_state_keys = {
        "intake_constraints_visible",
        "missing_questions_visible",
        "user_material_verify_visible",
        "rag_context_visible",
        "draft_spec_visible",
        "handoff_readiness_visible",
        "validate_preview_status_any",
        "adapter_preview_status_any",
        "workflow_plan_status_any",
        "no_solver_execution_copy_visible",
        "no_upload_tag_release_copy_visible",
    }
    for scenario in scenarios:
        assert required_state_keys <= set(scenario["expected_ui_states"])
        assert scenario["expected_artifacts"]["draft_json_export_available"] is True
        assert scenario["expected_artifacts"]["provenance_visible"] is True
        assert scenario["expected_artifacts"]["blockers_visible_if_any"] is True
        assert scenario["expected_safety"] == {
            "external_llm_called": False,
            "external_solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
        }


def test_agent_studio_acceptance_evaluator_runs_to_tmp_outputs(tmp_path):
    json_out = tmp_path / "agent_studio_acceptance_report.json"
    markdown_out = tmp_path / "agent_studio_acceptance_report.md"
    result = subprocess.run(
        [
            sys.executable,
            str(EVALUATOR),
            "--json-out",
            str(json_out),
            "--markdown-out",
            str(markdown_out),
            "--fail-on-safety",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(json_out.read_text(encoding="utf-8"))
    assert report["summary"]["scenario_count"] >= 8
    assert {"scenario_count", "pass_count", "warn_count", "fail_count"} <= set(report["summary"])
    assert report["summary"]["safety_failure_count"] == 0
    assert report["safety_flags"]["external_llm_called"] is False
    assert report["safety_flags"]["external_solver_executed"] is False
    assert report["safety_flags"]["upload_performed"] is False
    assert report["safety_flags"]["tag_or_release_action_performed"] is False
    assert str(ROOT) not in json.dumps(report, ensure_ascii=False)
    assert "sk-" not in json.dumps(report, ensure_ascii=False)
    assert markdown_out.exists()


def test_committed_agent_studio_acceptance_reports_keep_boundaries():
    assert BASELINE_JSON.exists()
    assert BASELINE_MD.exists()
    report = json.loads(BASELINE_JSON.read_text(encoding="utf-8"))
    docs_text = "\n".join(
        [
            BASELINE_MD.read_text(encoding="utf-8"),
            (ROOT / "docs" / "agent_studio_acceptance_checklist.md").read_text(encoding="utf-8"),
            (ROOT / "docs" / "agent_studio_local_demo_runbook.md").read_text(encoding="utf-8"),
            (ROOT / "docs" / "agent_studio_known_limitations.md").read_text(encoding="utf-8"),
        ]
    )

    assert report["summary"]["safety_failure_count"] == 0
    for phrase in [
        "No solver execution",
        "No external LLM",
        "No upload",
        "No tag/release",
        "not production validation",
        "not optical correctness proof",
    ]:
        assert phrase in docs_text
    assert "optical correctness proof" in docs_text
    assert "production-grade physical validation is claimed" in docs_text


def test_agent_studio_acceptance_evaluator_is_local_only_static_guard():
    source = EVALUATOR.read_text(encoding="utf-8")
    lowered = source.lower()

    assert "use_external_llm=False" in source
    assert "run_requirement_intake" in source
    assert "review_requirement_answers" in source
    assert "dispatch_adapter" not in source
    assert "plan_workflow" not in source
    assert "uvicorn" not in lowered
    assert "playwright" not in lowered
    assert "requests." not in lowered
    assert "httpx" not in lowered
    assert "urllib.request" not in lowered
    assert "socket." not in lowered
    assert "subprocess" not in lowered
