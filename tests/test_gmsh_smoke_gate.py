"""Gmsh smoke gate tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from optical_spec_agent.api.app import app
from optical_spec_agent.solvers.gmsh_smoke import run_gmsh_smoke
from optical_spec_agent.solvers.runtime import SolverRuntimeInfo


ROOT = Path(__file__).resolve().parents[1]
GATE_PATH = ROOT / "validation" / "solver" / "gmsh_smoke_gate.json"


def _cli_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update({"NO_COLOR": "1", "CLICOLOR": "0", "TERM": "dumb"})
    env.pop("OSA_ENABLE_LOCAL_SOLVER_EXECUTION", None)
    env.pop("OSA_ENABLE_GMSH_SMOKE", None)
    return env


def _fake_runtime() -> SolverRuntimeInfo:
    return SolverRuntimeInfo(
        name="gmsh",
        executable="/usr/bin/gmsh",
        available=True,
        version="4.mock",
        version_command=["gmsh --version"],
        detection_status="available_detected_not_executed",
        execution_supported=True,
        default_execution_enabled=False,
    )


def test_gmsh_gate_manifest_defaults_are_not_approved():
    gate = json.loads(GATE_PATH.read_text(encoding="utf-8"))
    assert gate["schema_version"] == "gmsh_smoke_gate.v0.1"
    assert gate["gate_status"] == "not_approved"
    assert gate["default_execution_enabled"] is False
    assert gate["ci_execution_enabled"] is False
    assert gate["pytest_execution_enabled"] is False
    assert gate["readiness_execution_enabled"] is False
    assert "OSA_ENABLE_LOCAL_SOLVER_EXECUTION=1" in gate["required_env"]
    assert "OSA_ENABLE_GMSH_SMOKE=1" in gate["required_env"]
    assert "--i-understand-this-runs-local-solver" in gate["required_cli_flag"]
    assert gate["safety_boundaries"]["no_solver_execution_by_default"] is True
    assert gate["safety_boundaries"]["no_optical_correctness_claim"] is True


def test_gmsh_dry_run_and_mock_do_not_call_subprocess(monkeypatch, tmp_path):
    monkeypatch.setattr("optical_spec_agent.solvers.gmsh_smoke.detect_solver_runtime", lambda _name: _fake_runtime())

    def fail_subprocess(*_args, **_kwargs):
        raise AssertionError("dry-run/mock must not call subprocess.run")

    monkeypatch.setattr("optical_spec_agent.solvers.gmsh_smoke.subprocess.run", fail_subprocess)

    dry = run_gmsh_smoke(mode="dry_run", output_dir=tmp_path / "dry")
    mock = run_gmsh_smoke(mode="mock", output_dir=tmp_path / "mock")
    assert dry["status"] == "pass"
    assert mock["status"] == "pass"
    assert dry["safety_flags"]["solver_execution_performed"] is False
    assert mock["safety_flags"]["solver_execution_performed"] is False
    assert dry["command_redacted"] == "not executed (dry-run)"
    assert mock["command_redacted"] == "not executed (mock)"
    assert (tmp_path / "dry" / "gmsh_smoke.geo").exists()
    assert (tmp_path / "mock" / "gmsh_smoke.geo").exists()


def test_live_mode_refuses_without_env_or_flag(monkeypatch, tmp_path):
    monkeypatch.setattr("optical_spec_agent.solvers.gmsh_smoke.detect_solver_runtime", lambda _name: _fake_runtime())
    monkeypatch.delenv("OSA_ENABLE_LOCAL_SOLVER_EXECUTION", raising=False)
    monkeypatch.delenv("OSA_ENABLE_GMSH_SMOKE", raising=False)
    evidence = run_gmsh_smoke(mode="live", output_dir=tmp_path)
    assert evidence["status"] == "blocked"
    assert evidence["safety_flags"]["solver_execution_performed"] is False
    assert any("OSA_ENABLE_LOCAL_SOLVER_EXECUTION" in item for item in evidence["failures"])
    assert any("--i-understand-this-runs-local-solver" in item for item in evidence["failures"])


def test_gmsh_smoke_api_exposes_only_dry_run_and_mock():
    client = TestClient(app)
    openapi = client.get("/openapi.json").json()
    paths = openapi["paths"]
    assert "/api/solvers/runtime" in paths
    assert "/api/solvers/gmsh-smoke/dry-run" in paths
    assert "/api/solvers/gmsh-smoke/mock" in paths
    assert "/api/solvers/gmsh-smoke/live" not in paths
    assert "/api/solvers/gmsh-smoke/run" not in paths

    dry = client.post("/api/solvers/gmsh-smoke/dry-run").json()
    mock = client.post("/api/solvers/gmsh-smoke/mock").json()
    assert dry["solver_execution_performed"] is False
    assert mock["solver_execution_performed"] is False
    assert dry["evidence"]["safety_flags"]["external_llm_called"] is False
    assert mock["evidence"]["safety_flags"]["upload_performed"] is False


def test_gmsh_smoke_cli_dry_run_and_mock_work(tmp_path):
    for mode in ("--dry-run", "--mock"):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "optical_spec_agent",
                "gmsh-smoke",
                mode,
                "--json",
                "--output-dir",
                str(tmp_path / mode.removeprefix("--")),
            ],
            cwd=ROOT,
            env=_cli_env(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        payload = json.loads(result.stdout)
        assert payload["status"] == "pass"
        assert payload["safety_flags"]["solver_execution_performed"] is False
        assert payload["safety_flags"]["external_llm_called"] is False
        assert payload["safety_flags"]["upload_performed"] is False
        assert payload["safety_flags"]["tag_or_release_action_performed"] is False


def test_gmsh_smoke_script_live_refuses_by_default(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_gmsh_smoke.py"),
            "--live",
            "--json",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=ROOT,
        env=_cli_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        check=False,
    )
    assert result.returncode != 0
    payload = json.loads(result.stdout)
    assert payload["status"] == "blocked"
    assert payload["safety_flags"]["solver_execution_performed"] is False
    assert payload["safety_flags"]["network_call_performed"] is False
    assert payload["safety_flags"]["external_llm_called"] is False


def test_gmsh_docs_preserve_non_claims():
    combined = "\n".join(
        path.read_text(encoding="utf-8")
        for path in [
            ROOT / "docs" / "local_solver_runtime_detection.md",
            ROOT / "docs" / "gmsh_smoke_gate.md",
            ROOT / "docs" / "gmsh_smoke_runbook.md",
            ROOT / "docs" / "local_solver_execution_policy.md",
        ]
    )
    assert "No solver execution by default" in combined or "no-execute-by-default" in combined
    assert "No external LLM" in combined or "external LLM" in combined
    assert "No upload" in combined or "upload" in combined
    assert "No tag or release action" in combined or "tags/releases" in combined
    assert "not production validation" in combined
    assert "not optical correctness proof" in combined
