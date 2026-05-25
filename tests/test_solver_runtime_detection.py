"""Local solver runtime detection tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from optical_spec_agent.api.app import app
from optical_spec_agent.solvers.runtime import (
    SUPPORTED_SOLVERS,
    detect_all_solver_runtimes,
    detect_solver_runtime,
    get_solver_runtime_registry,
)


ROOT = Path(__file__).resolve().parents[1]


def _cli_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update({"NO_COLOR": "1", "CLICOLOR": "0", "TERM": "dumb"})
    env.pop("OSA_ENABLE_LOCAL_SOLVER_EXECUTION", None)
    env.pop("OSA_ENABLE_GMSH_SMOKE", None)
    return env


def test_detect_all_solver_runtimes_returns_expected_entries():
    result = get_solver_runtime_registry()
    names = {item.name for item in result.solvers}
    assert set(SUPPORTED_SOLVERS) == names
    assert result.default_solver_execution_enabled is False
    assert result.optional_solver_execution_required is True
    assert result.safety_flags["solver_simulation_executed"] is False
    assert result.safety_flags["external_llm_called"] is False
    assert result.safety_flags["upload_performed"] is False
    assert result.safety_flags["tag_or_release_action_performed"] is False
    for item in result.solvers:
        assert item.default_execution_enabled is False
        assert item.detection_status.endswith("_not_executed")


def test_unavailable_solver_does_not_fail(monkeypatch):
    monkeypatch.setattr("optical_spec_agent.solvers.runtime.shutil.which", lambda _name: None)
    monkeypatch.setattr("optical_spec_agent.solvers.runtime.importlib.util.find_spec", lambda _name: None)

    solvers = detect_all_solver_runtimes()
    assert {item.name for item in solvers} == set(SUPPORTED_SOLVERS)
    assert all(item.available is False for item in solvers)
    assert all(item.detection_status == "not_detected_not_executed" for item in solvers)

    unsupported = detect_solver_runtime("unknown-solver")
    assert unsupported.available is False
    assert unsupported.detection_status == "unsupported_not_executed"


def test_solver_runtime_api_returns_no_execution_flags():
    client = TestClient(app)
    response = client.get("/api/solvers/runtime")
    assert response.status_code == 200
    payload = response.json()
    assert payload["external_solver_executed"] is False
    assert payload["external_llm_required"] is False
    assert payload["default_solver_execution_enabled"] is False
    assert payload["optional_solver_execution_required"] is True
    assert payload["safety_flags"]["solver_simulation_executed"] is False
    assert {item["name"] for item in payload["solvers"]} == set(SUPPORTED_SOLVERS)


def test_solver_runtime_cli_json_works():
    result = subprocess.run(
        [sys.executable, "-m", "optical_spec_agent", "solver-runtime", "--json"],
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
    assert payload["default_solver_execution_enabled"] is False
    assert payload["optional_solver_execution_required"] is True
    assert {item["name"] for item in payload["solvers"]} == set(SUPPORTED_SOLVERS)
