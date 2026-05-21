"""Public contract compatibility fixture checks."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "examples" / "public_contract"


def _fixture(name: str) -> dict:
    path = FIXTURE_DIR / name
    assert path.exists(), name
    return json.loads(path.read_text(encoding="utf-8"))


def test_public_contract_fixtures_exist():
    for name in [
        "adapter_list_shape.json",
        "workflow_plan_shape.json",
        "schema_public_fields.json",
        "cli_commands.json",
        "no_default_execution_guarantees.json",
    ]:
        assert (FIXTURE_DIR / name).exists()


def test_adapter_list_fixture_contains_expected_adapter_names_and_keys():
    fixture = _fixture("adapter_list_shape.json")
    assert fixture["top_level_keys"] == ["adapters"]
    assert set(fixture["expected_adapter_names"]) == {
        "meep",
        "mpb",
        "gmsh",
        "elmer",
        "optiland",
    }
    assert "tool_name" in fixture["adapter_required_keys"]
    assert fixture["preview_endpoints_included"] is False


def test_workflow_and_schema_fixtures_capture_stable_shapes():
    workflow = _fixture("workflow_plan_shape.json")
    for key in [
        "schema_version",
        "input_text",
        "planned_steps",
        "parser_mode",
        "selected_tool",
        "execute_policy",
        "expected_artifacts",
        "risk_flags",
        "limitations",
        "warnings",
    ]:
        assert key in workflow["top_level_keys"]
    assert workflow["required_execute_policy"] == "no_execute_by_default"

    schema = _fixture("schema_public_fields.json")
    assert "task" in schema["top_level_sections"]
    assert "physics" in schema["top_level_sections"]
    assert "simulation.solver_method" in schema["core_public_fields"]
    assert schema["preview_endpoints_included"] is False


def test_cli_and_no_default_guarantees_fixtures_are_safe():
    cli = _fixture("cli_commands.json")
    assert cli["console_script"] == "optical-spec"
    assert "adapter-list" in cli["documented_command_names"]
    assert "workflow-plan" in cli["documented_command_names"]
    assert cli["preview_endpoints_included"] is False

    guarantees = _fixture("no_default_execution_guarantees.json")
    assert guarantees["guarantees"]["external_solver_executed_by_default"] is False
    assert guarantees["guarantees"]["external_llm_called_by_default"] is False
    assert guarantees["guarantees"]["proprietary_solver_required_by_default"] is False
    assert guarantees["guarantees"]["upload_performed_by_default"] is False
    assert guarantees["guarantees"]["tag_created_by_default"] is False
    assert guarantees["guarantees"]["release_created_by_default"] is False
