#!/usr/bin/env python3
"""Check the narrow v1.0 frozen public surface compatibility baseline."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from optical_spec_agent import __version__
from optical_spec_agent.models.spec import (
    GeometryMaterialSection,
    OpticalSpec,
    OutputSection,
    PhysicsSection,
    SimulationSection,
    TaskSection,
)


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "docs" / "public_contract_manifest.json"
FIXTURE_DIR = ROOT / "examples" / "public_contract"

SECTION_MODELS = {
    "task": TaskSection,
    "physics": PhysicsSection,
    "geometry_material": GeometryMaterialSection,
    "simulation": SimulationSection,
    "output": OutputSection,
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AssertionError(f"Missing file: {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _check_manifest_governance(manifest: dict[str, Any], report: dict[str, Any]) -> None:
    _require(manifest["version_scope"] == "0.9.0rc9.dev0", "Unexpected version_scope")
    _require(__version__ == "0.9.0rc9.dev0", "Unexpected package __version__")
    _require(
        manifest["current_public_prerelease"] == "v0.9.0rc8",
        "Unexpected current public prerelease",
    )
    _require(
        manifest["package"]["version_behavior"]
        == "project.version and optical_spec_agent.__version__ match",
        "Package version semantics are missing",
    )

    frozen = manifest["frozen_surface"]
    _require(frozen["api_endpoints"] == [], "Preview /api endpoints must not be frozen")
    frozen_text = "\n".join(frozen["items"])
    for phrase in [
        "optical-spec console script",
        "documented CLI command names",
        "core schema public fields",
        "adapter registry names",
        "adapter-list --json top-level shape",
        "workflow-plan --json top-level shape",
        "no-default solver/LLM/proprietary guarantees",
    ]:
        _require(phrase in frozen_text, f"Frozen surface item missing: {phrase}")

    preview_and_governance = (
        manifest["preview_surface"]["api_endpoints"]
        + manifest["maintainer_governance_surface"]["api_endpoints"]
    )
    _require(preview_and_governance, "Expected preview/governance endpoint classifications")
    _require(
        not set(preview_and_governance).intersection(frozen["api_endpoints"]),
        "Preview/governance endpoints cannot be frozen",
    )

    no_goals = set(manifest["non_goals"])
    for phrase in [
        "production-grade physical validation",
        "formal convergence proof",
        "default external solver execution",
        "default external LLM requirement",
        "default proprietary solver dependency",
    ]:
        _require(phrase in no_goals, f"Non-goal missing: {phrase}")

    report["manifest"] = {
        "version_scope": manifest["version_scope"],
        "current_public_prerelease": manifest["current_public_prerelease"],
        "frozen_api_endpoint_count": len(frozen["api_endpoints"]),
        "preview_governance_endpoint_count": len(preview_and_governance),
    }


def _check_console_script_and_commands(
    fixture: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]
) -> None:
    console_script = fixture["console_script"]
    _require(console_script == manifest["package"]["console_script"], "Console script mismatch")
    _require(shutil.which(console_script) is not None, "optical-spec console script not found")

    help_result = _run_cli([console_script, "--help"])
    _require(help_result.returncode == 0, help_result.stdout + help_result.stderr)
    help_text = help_result.stdout + help_result.stderr

    commands = fixture["documented_command_names"]
    manifest_commands = manifest["cli"]["documented_command_names"]
    _require(commands == manifest_commands, "CLI command fixture does not match manifest")
    missing = [command for command in commands if command not in help_text]
    _require(not missing, f"Documented CLI commands missing from help: {missing}")

    report["cli"] = {
        "console_script": console_script,
        "documented_command_count": len(commands),
    }


def _check_adapter_list(
    fixture: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]
) -> None:
    result = _run_cli(["optical-spec", "adapter-list", "--json"])
    _require(result.returncode == 0, result.stdout + result.stderr)
    payload = json.loads(result.stdout)

    for key in fixture["top_level_keys"]:
        _require(key in payload, f"adapter-list missing top-level key: {key}")
    _require(
        fixture["top_level_keys"] == manifest["cli"]["json_top_level_shapes"]["adapter-list"],
        "adapter-list shape fixture does not match manifest",
    )

    adapter_names = {item["tool_name"] for item in payload["adapters"]}
    expected = set(fixture["expected_adapter_names"])
    _require(adapter_names == expected, f"Adapter names mismatch: {sorted(adapter_names)}")

    required_keys = set(fixture["adapter_required_keys"])
    for adapter in payload["adapters"]:
        missing = required_keys - set(adapter)
        _require(not missing, f"Adapter entry missing keys for {adapter.get('tool_name')}: {missing}")

    manifest_names = {item["name"] for item in manifest["adapters"]}
    _require(manifest_names == expected, "Adapter fixture does not match manifest adapter names")
    report["adapter_list"] = {
        "top_level_keys": fixture["top_level_keys"],
        "adapter_names": sorted(adapter_names),
    }


def _check_workflow_plan(
    fixture: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]
) -> None:
    example_path = fixture["example_path"]
    result = _run_cli(["optical-spec", "workflow-plan", example_path, "--json"])
    _require(result.returncode == 0, result.stdout + result.stderr)
    payload = json.loads(result.stdout)

    for key in fixture["top_level_keys"]:
        _require(key in payload, f"workflow-plan missing top-level key: {key}")
    _require(
        fixture["top_level_keys"] == manifest["workflow"]["workflow_plan_public_keys"],
        "workflow-plan fixture does not match manifest",
    )
    _require(
        payload["execute_policy"] == fixture["required_execute_policy"],
        "workflow-plan execute_policy changed",
    )
    _require(
        payload["execute_policy"] == manifest["workflow"]["execute_policy_default"],
        "workflow execute policy no longer matches manifest",
    )

    report["workflow_plan"] = {
        "top_level_keys": fixture["top_level_keys"],
        "execute_policy": payload["execute_policy"],
    }


def _check_schema_public_fields(
    fixture: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]
) -> None:
    top_level_fields = set(OpticalSpec.model_fields)
    for field_name in manifest["schema"]["public_top_level_fields"]:
        _require(field_name in top_level_fields, f"Missing OpticalSpec field: {field_name}")

    for section in fixture["top_level_sections"]:
        _require(section in SECTION_MODELS, f"Unknown public schema section: {section}")
        _require(section in top_level_fields, f"Missing schema section: {section}")

    for field_path in fixture["core_public_fields"]:
        section, field_name = field_path.split(".", 1)
        model = SECTION_MODELS[section]
        _require(
            field_name in model.model_fields,
            f"Missing core public schema field: {field_path}",
        )

    _require(manifest["schema"]["external_llm_required_by_default"] is False, "LLM default changed")
    _require(
        manifest["schema"]["external_solver_required_for_validation"] is False,
        "Solver default changed",
    )

    report["schema"] = {
        "top_level_field_count": len(manifest["schema"]["public_top_level_fields"]),
        "core_public_field_count": len(fixture["core_public_fields"]),
    }


def _check_no_default_guarantees(
    fixture: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]
) -> None:
    guarantees = fixture["guarantees"]
    for key, expected in guarantees.items():
        _require(expected is False, f"Guarantee fixture must keep {key}=false")

    for doc in fixture["docs"]:
        doc_path = ROOT / doc
        _require(doc_path.exists(), f"No-default guarantee doc missing: {doc}")

    for adapter in manifest["adapters"]:
        _require(
            adapter["requires_external_solver_by_default"] is False,
            f"Adapter default solver behavior changed: {adapter['name']}",
        )
    _require(manifest["workflow"]["external_solver_required_by_default"] is False, "Workflow solver default changed")
    _require(manifest["workflow"]["external_llm_required_by_default"] is False, "Workflow LLM default changed")

    report["no_default_execution_guarantees"] = guarantees


def _write_report_if_requested(report: dict[str, Any]) -> None:
    report_path = os.environ.get("OSA_V1_CONTRACT_COMPAT_REPORT")
    if not report_path:
        return
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    report: dict[str, Any] = {
        "schema_version": "v1_frozen_surface_compatibility.v1",
        "passed": False,
        "solver_execution_performed": False,
        "external_llm_called": False,
        "upload_performed": False,
        "tag_created": False,
        "release_created": False,
    }

    try:
        manifest = _load_json(MANIFEST_PATH)
        _check_manifest_governance(manifest, report)
        _check_console_script_and_commands(
            _load_json(FIXTURE_DIR / "cli_commands.json"), manifest, report
        )
        _check_adapter_list(
            _load_json(FIXTURE_DIR / "adapter_list_shape.json"), manifest, report
        )
        _check_workflow_plan(
            _load_json(FIXTURE_DIR / "workflow_plan_shape.json"), manifest, report
        )
        _check_schema_public_fields(
            _load_json(FIXTURE_DIR / "schema_public_fields.json"), manifest, report
        )
        _check_no_default_guarantees(
            _load_json(FIXTURE_DIR / "no_default_execution_guarantees.json"),
            manifest,
            report,
        )
    except Exception as exc:  # pragma: no cover - exercised by command failure.
        report["error"] = str(exc)
        _write_report_if_requested(report)
        print(f"V1 FROZEN SURFACE COMPATIBILITY FAILED: {exc}", file=sys.stderr)
        return 1

    report["passed"] = True
    _write_report_if_requested(report)

    print("V1 FROZEN SURFACE COMPATIBILITY PASSED")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO EXTERNAL LLM CALLED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
