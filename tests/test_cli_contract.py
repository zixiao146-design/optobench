"""Regression tests for the documented public CLI contract."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def _cli_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "NO_COLOR": "1",
            "CLICOLOR": "0",
            "TERM": "dumb",
            "COLUMNS": "200",
            "FORCE_COLOR": "0",
        }
    )
    return env


def _plain(text: str) -> str:
    return ANSI_RE.sub("", text)


def _normalized(text: str) -> str:
    return " ".join(_plain(text).split())


def _load_public_contract_manifest() -> dict:
    path = ROOT / "docs" / "public_contract_manifest.json"
    assert path.exists()
    return json.loads(path.read_text(encoding="utf-8"))


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["optical-spec", *args],
        cwd=ROOT,
        env=_cli_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )


def test_optical_spec_help_lists_public_commands():
    result = _run_cli("--help")
    assert result.returncode == 0, result.stdout + result.stderr
    for command in [
        "parse",
        "validate",
        "schema",
        "adapter-list",
        "adapter-generate",
        "llm-eval",
        "workflow-plan",
        "workflow-run",
        "workflow-replay",
        "workflow-report",
        "solver-runtime",
        "gmsh-smoke",
        "requirement-intake",
        "requirement-review",
        "material-validate",
        "rag-search",
        "llm-providers",
    ]:
        assert command in result.stdout

    contract = (ROOT / "docs" / "cli_contract.md").read_text(encoding="utf-8")
    for command in ["parse", "validate", "schema", "adapter-list", "workflow-plan"]:
        assert f"`{command}`" in contract

    manifest = _load_public_contract_manifest()
    for command in manifest["cli"]["documented_command_names"]:
        assert command in result.stdout
        assert f"`{command}`" in contract


def test_documented_help_fragments_remain_available():
    help_checks = {
        ("parse", "--help"): ["--parser", "--llm-provider", "--json", "--output"],
        ("schema", "--help"): ["--output"],
        ("validate", "--help"): ["PATH"],
        ("adapter-list", "--help"): ["--json"],
        ("workflow-plan", "--help"): ["--parser", "--llm-provider", "--tool", "--json"],
        ("solver-runtime", "--help"): ["--json"],
        ("gmsh-smoke", "--help"): ["--dry-run", "--mock", "--live", "--json"],
        ("requirement-intake", "--help"): ["--text", "--use-external-llm", "--json"],
        ("requirement-review", "--help"): ["--intake-file", "--answers-file", "--output", "--json"],
        ("material-validate", "--help"): ["--file", "--format", "--json"],
        ("rag-search", "--help"): ["--query", "--top-k", "--json"],
        ("llm-providers", "--help"): ["--json"],
    }
    for args, fragments in help_checks.items():
        result = _run_cli(*args)
        assert result.returncode == 0, result.stdout + result.stderr
        output = _normalized(result.stdout)
        for fragment in fragments:
            assert fragment in output


def test_offline_json_commands_have_stable_top_level_shape(tmp_path):
    manifest = _load_public_contract_manifest()
    schema_path = tmp_path / "schema.json"
    schema = _run_cli("schema", "--output", str(schema_path))
    assert schema.returncode == 0, schema.stdout + schema.stderr
    schema_data = json.loads(schema_path.read_text(encoding="utf-8"))
    assert {"task", "physics", "simulation", "output"} <= set(schema_data["properties"])

    adapters = _run_cli("adapter-list", "--json")
    assert adapters.returncode == 0, adapters.stdout + adapters.stderr
    adapter_data = json.loads(adapters.stdout)
    assert set(manifest["cli"]["json_top_level_shapes"]["adapter-list"]) <= set(adapter_data)
    assert isinstance(adapter_data["adapters"], list)
    assert {"meep", "mpb", "gmsh", "elmer", "optiland"} <= {
        item["tool_name"] for item in adapter_data["adapters"]
    }
    for item in adapter_data["adapters"]:
        assert {
            "tool_name",
            "display_name",
            "solver_family",
            "output_language",
            "output_extension",
            "current_status",
            "limitations",
        } <= set(item)

    plan = _run_cli(
        "workflow-plan",
        "用 MPB 计算二维光子晶体 band diagram。",
        "--parser",
        "hybrid",
        "--llm-provider",
        "mock",
        "--tool",
        "mpb",
        "--json",
    )
    assert plan.returncode == 0, plan.stdout + plan.stderr
    plan_data = json.loads(plan.stdout)
    assert set(manifest["cli"]["json_top_level_shapes"]["workflow-plan"]) <= set(plan_data)
    assert plan_data["schema_version"] == "workflow_plan.v0.9"
    assert plan_data["selected_tool"] == "mpb"
    assert plan_data["execute_policy"] == "no_execute_by_default"

    intake = _run_cli(
        "requirement-intake",
        "--text",
        "Design a Si waveguide at 1550 nm with Meep FDTD.",
        "--json",
    )
    assert intake.returncode == 0, intake.stdout + intake.stderr
    intake_data = json.loads(intake.stdout)
    assert {"original_text", "safety_flags", "external_llm_called"} <= set(intake_data)
    assert intake_data["safety_flags"]["external_llm_called"] is False

    intake_file = tmp_path / "intake.json"
    answers_file = tmp_path / "answers.json"
    draft_file = tmp_path / "draft_spec.json"
    intake_file.write_text(json.dumps(intake_data), encoding="utf-8")
    answers_file.write_text(
        json.dumps(
            [
                {
                    "question_id": "missing:geometry_or_dimensions",
                    "field_name": "geometry_or_dimensions",
                    "value": "core width 500 nm, height 220 nm",
                    "status": "user_provided",
                }
            ]
        ),
        encoding="utf-8",
    )
    review = _run_cli(
        "requirement-review",
        "--intake-file",
        str(intake_file),
        "--answers-file",
        str(answers_file),
        "--output",
        str(draft_file),
        "--json",
    )
    assert review.returncode == 0, review.stdout + review.stderr
    review_data = json.loads(review.stdout)
    assert set(manifest["cli"]["json_top_level_shapes"]["requirement-review"]) <= set(review_data)
    assert review_data["safety_flags"]["external_solver_executed"] is False
    assert review_data["safety_flags"]["upload_performed"] is False
    assert review_data["safety_flags"]["tag_or_release_action_performed"] is False
    assert review_data["draft_optical_spec"]["_draft_metadata"]["review_only"] is True
    assert draft_file.exists()

    rag = _run_cli("rag-search", "--query", "Si waveguide 1550 nm", "--json")
    assert rag.returncode == 0, rag.stdout + rag.stderr
    rag_data = json.loads(rag.stdout)
    assert {"query", "contexts", "retrieval_mode"} <= set(rag_data)
    assert rag_data["retrieval_mode"] == "local_lexical"

    providers = _run_cli("llm-providers", "--json")
    assert providers.returncode == 0, providers.stdout + providers.stderr
    provider_data = json.loads(providers.stdout)
    assert {"providers", "external_llm_called", "api_key_returned"} <= set(provider_data)
    assert provider_data["api_key_returned"] is False


def test_parse_rule_json_is_offline_default_path():
    result = _run_cli(
        "parse",
        "用 Meep FDTD 仿真金纳米球散射。",
        "--parser",
        "rule",
        "--json",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    data = json.loads(result.stdout)
    assert data["simulation"]["software_tool"]["value"] == "meep"
    assert data["simulation"]["solver_method"]["value"] == "fdtd"


def test_manifest_runnable_cli_commands_exit_successfully():
    manifest = _load_public_contract_manifest()
    contract = (ROOT / "docs" / "cli_contract.md").read_text(encoding="utf-8")
    for item in manifest["cli"]["commands"]:
        command = item["name"]
        assert command.startswith("optical-spec")
        result = subprocess.run(
            shlex.split(command),
            cwd=ROOT,
            env=_cli_env(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        if item["json_output"]:
            json.loads(result.stdout)
        command_name = shlex.split(command)[1] if len(shlex.split(command)) > 1 else "--help"
        if command_name != "--help":
            assert f"`{command_name}`" in contract
