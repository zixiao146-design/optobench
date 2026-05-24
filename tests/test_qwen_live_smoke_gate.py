from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_APPROVAL_PHRASE = (
    "I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake."
)


def _run_script(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    run_env = os.environ.copy()
    for name in [
        "OSA_ENABLE_EXTERNAL_LLM",
        "OSA_LLM_PROVIDER",
        "OSA_LLM_MODEL",
        "OSA_LLM_BASE_URL",
        "OSA_LLM_API_KEY_ENV",
        "DASHSCOPE_API_KEY",
        "OSA_RUN_OPTIONAL_GMSH_VALIDATION",
        "OSA_RUN_OPTIONAL_MEEP_VALIDATION",
        "OSA_RUN_OPTIONAL_MPB_VALIDATION",
        "OSA_RUN_OPTIONAL_OPTILAND_VALIDATION",
        "OSA_RUN_OPTIONAL_ELMER_VALIDATION",
    ]:
        run_env.pop(name, None)
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, "scripts/run_qwen_live_smoke.py", *args],
        cwd=ROOT,
        env=run_env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_qwen_live_smoke_gate_files_and_non_approval_status():
    gate_path = ROOT / "validation/llm/qwen_live_smoke_gate.json"
    gate_doc = ROOT / "docs/qwen_live_smoke_gate.md"
    manual_packet = ROOT / "docs/qwen_live_smoke_manual_packet.md"
    template = ROOT / "docs/qwen_live_smoke_verification_template.md"
    script = ROOT / "scripts/run_qwen_live_smoke.py"
    checker = ROOT / "scripts/check_qwen_live_smoke_gate.py"

    for path in [gate_path, gate_doc, manual_packet, template, script, checker]:
        assert path.exists(), path

    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    assert gate["schema_version"] == "qwen_live_smoke_gate.v0.1"
    assert gate["package_version"] == "0.9.0rc9"
    assert gate["gate_status"] == "not_approved"
    assert gate["execution_mode"] == "manual_only"
    assert gate["required_approval_phrase"] == REQUIRED_APPROVAL_PHRASE
    assert gate["safety_boundaries"]["codex_automation_must_not_run_live_smoke"] is True
    assert gate["safety_boundaries"]["default_external_llm_called"] is False

    gate_text = gate_doc.read_text(encoding="utf-8")
    assert "Qwen live smoke is not approved by default" in gate_text
    assert "Codex / automation must not run the live smoke" in gate_text
    assert "readiness suite must not call Qwen/DashScope" in gate_text
    assert REQUIRED_APPROVAL_PHRASE in gate_text
    assert "not optical correctness evidence" in gate_text

    packet_text = manual_packet.read_text(encoding="utf-8")
    assert "Codex / automation must not run these commands" in packet_text
    assert "export DASHSCOPE_API_KEY=<secret>" in packet_text
    assert "sk-" not in packet_text


def test_qwen_live_smoke_checker_passes_and_reports_not_approved():
    result = subprocess.run(
        [sys.executable, "scripts/check_qwen_live_smoke_gate.py", "--json"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "passed"
    assert payload["gate_status"] == "not_approved"
    assert payload["live_smoke_approved"] is False
    assert payload["default_external_llm_called"] is False
    assert payload["no_network_call_by_default"] is True


def test_qwen_live_smoke_dry_run_never_calls_network_or_records_key_values():
    result = _run_script(
        "--dry-run",
        "--json",
        "--text",
        "Design a Si waveguide at 1550 nm with SiO2 cladding.",
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    dumped = json.dumps(payload)
    assert payload["status"] == "dry_run"
    assert payload["called"] is False
    assert payload["network_call_performed"] is False
    assert payload["llm_call_audit"]["blocked_reason"] == "dry_run"
    assert payload["redacted_prompt_preview"]
    assert payload["safety_flags"]["external_solver_executed"] is False
    assert payload["safety_flags"]["upload_performed"] is False
    assert payload["safety_flags"]["tag_or_release_action_performed"] is False
    assert "sk-" not in dumped
    assert "DASHSCOPE_API_KEY=" not in dumped


def test_qwen_live_smoke_dry_run_writes_redacted_outputs(tmp_path):
    json_path = tmp_path / "qwen_dry_run.json"
    markdown_path = tmp_path / "qwen_dry_run.md"

    result = _run_script(
        "--dry-run",
        "--text",
        "Design a Si waveguide at 1550 nm with SiO2 cladding.",
        "--output",
        str(json_path),
        "--markdown-output",
        str(markdown_path),
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")
    dumped = json.dumps(payload) + markdown
    assert payload["status"] == "dry_run"
    assert payload["called"] is False
    assert payload["network_call_performed"] is False
    assert payload["llm_suggestions"] == []
    assert "NO API KEY VALUE RECORDED" in markdown
    assert "sk-" not in dumped
    assert "DASHSCOPE_API_KEY=" not in dumped


def test_qwen_live_smoke_mock_writes_proposed_suggestions_without_network(tmp_path):
    json_path = tmp_path / "qwen_mock.json"
    markdown_path = tmp_path / "qwen_mock.md"

    result = _run_script(
        "--mock",
        "--text",
        "Design a Si waveguide at 1550 nm with SiO2 cladding.",
        "--output",
        str(json_path),
        "--markdown-output",
        str(markdown_path),
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")
    dumped = json.dumps(payload) + markdown
    assert payload["status"] == "mock"
    assert payload["provider"] == "mock_openai_compatible"
    assert payload["called"] is True
    assert payload["network_call_performed"] is False
    assert payload["llm_call_audit"]["output_status"] == "mocked"
    assert payload["llm_suggestions"]
    suggestion = payload["llm_suggestions"][0]
    assert suggestion["status"] == "proposed"
    assert suggestion["confirmed"] is False
    assert "proposed / not confirmed" in markdown
    assert "sk-" not in dumped
    assert "DASHSCOPE_API_KEY=" not in dumped


def test_qwen_live_smoke_live_mode_refuses_without_exact_manual_gates():
    result = _run_script("--json", "--text", "Design a Si waveguide.")
    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["status"] == "blocked"
    assert payload["called"] is False
    assert payload["network_call_performed"] is False
    assert payload["blocked_reason"] in {
        "approval_phrase_missing_or_mismatched",
        "environment_gate_missing",
        "api_key_env_missing",
    }

    result_with_phrase = _run_script(
        "--json",
        "--approval-phrase",
        REQUIRED_APPROVAL_PHRASE,
        "--text",
        "Design a Si waveguide.",
        env={
            "OSA_ENABLE_EXTERNAL_LLM": "1",
            "OSA_LLM_PROVIDER": "qwen_dashscope",
            "OSA_LLM_MODEL": "qwen-test-model",
            "OSA_LLM_BASE_URL": "https://example.invalid/v1",
            "OSA_LLM_API_KEY_ENV": "DASHSCOPE_API_KEY",
        },
    )
    assert result_with_phrase.returncode == 2
    payload = json.loads(result_with_phrase.stdout)
    assert payload["status"] == "blocked"
    assert payload["called"] is False
    assert payload["blocked_reason"] == "api_key_env_missing"


def test_qwen_live_smoke_refuses_optional_solver_opt_in_even_for_dry_run():
    result = _run_script(
        "--dry-run",
        "--json",
        "--text",
        "Design a Si waveguide.",
        env={"OSA_RUN_OPTIONAL_MEEP_VALIDATION": "1"},
    )

    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["status"] == "blocked"
    assert payload["blocked_reason"] == "optional_solver_opt_in_set"
    assert payload["network_call_performed"] is False


def test_qwen_live_smoke_not_wired_into_default_execution_paths():
    forbidden_paths = [
        ROOT / ".github/workflows/ci.yml",
        ROOT / "scripts/run_rc9_v1_readiness_suite.sh",
        ROOT / "scripts/run_quality_gates.sh",
        ROOT / "examples/api/frontend_fixture_manifest.json",
    ]
    for path in forbidden_paths:
        assert path.exists(), path
        assert "run_qwen_live_smoke.py" not in path.read_text(encoding="utf-8")
