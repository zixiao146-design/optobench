"""Public contract manifest checks for the approved v1.0 freeze."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from optical_spec_agent.api.app import app
from optical_spec_agent.adapters.registry import list_adapters


ROOT = Path(__file__).resolve().parents[1]


def _load_manifest() -> dict:
    path = ROOT / "docs" / "public_contract_manifest.json"
    assert path.exists()
    return json.loads(path.read_text(encoding="utf-8"))


def test_public_contract_manifest_baseline_and_package_metadata():
    manifest = _load_manifest()
    assert manifest["version_scope"] == "0.9.0rc9.dev0"
    assert manifest["current_public_prerelease"] == "v0.9.0rc8"
    freeze = manifest["public_contract_freeze"]
    assert freeze["status"] == "approved"
    assert freeze["approval_type"] == "maintainer-approved documentation freeze"
    assert freeze["approval_date"] == "2026-05-16"
    assert freeze["freeze_baseline_commit"] == (
        "6e7ddf9c1811685c12db16bffb55cd76455267fe"
    )
    assert freeze["status_doc"] == "docs/v1_0_public_contract_freeze_status.md"
    assert freeze["does_not_publish_pypi"] is True
    assert freeze["does_not_create_tag_or_release"] is True
    assert manifest["release_state"]["v1_0_0_released"] is False
    assert manifest["release_state"]["v0_9_0rc5_tag_created"] is True
    assert manifest["release_state"]["v0_9_0rc6_tag_created"] is True
    assert manifest["release_state"]["v0_9_0rc7_tag_created"] is True
    assert manifest["release_state"]["v0_9_0rc8_tag_created"] is True
    assert manifest["release_state"]["pypi_published"] is False
    assert manifest["release_state"]["testpypi_uploaded"] is True
    assert manifest["release_state"]["testpypi_uploaded_version"] == "0.9.0rc6.dev0"
    assert manifest["release_state"]["testpypi_upload_for_0_9_0rc6_performed"] is False
    assert manifest["release_state"]["testpypi_upload_for_0_9_0rc7_dev0_performed"] is False
    assert manifest["release_state"]["testpypi_upload_for_0_9_0rc8_dev0_performed"] is False
    assert (
        manifest["release_state"]["testpypi_status_doc"]
        == "docs/testpypi_status_v0.9.0rc6.dev0.md"
    )
    assert manifest["package"]["name"] == "optical-spec-agent"
    assert manifest["package"]["console_script"] == "optical-spec"
    api_contract = manifest["api_contract_version"]
    assert api_contract["current"] == "0.1"
    assert "candidate" in api_contract["status"]
    assert "not full v1.0 frozen API" in api_contract["status"]
    assert manifest["manifest_version"] == "public_contract_manifest.v0.2"
    assert manifest["last_classification_audit"] == "2026-05-21"
    for key in [
        "classification_policy_doc",
        "change_governance_policy_doc",
        "promotion_workflow_doc",
        "promotion_review_doc",
        "candidate_api_decision_matrix_doc",
        "promotion_readiness_checklist_doc",
        "promotion_decision_template_doc",
        "deprecation_policy_doc",
        "endpoint_addition_checklist_doc",
        "change_request_template_doc",
        "v1_0_frozen_surface_compatibility_doc",
    ]:
        assert (ROOT / manifest[key]).exists(), key
    assert manifest["last_promotion_review"] == "2026-05-21"
    assert manifest["promotion_review_result"] == "no_new_frozen_promotions"
    assert (
        manifest["frozen_surface_compatibility_script"]
        == "scripts/check_v1_0_frozen_surface_compatibility.py"
    )
    assert (ROOT / manifest["frozen_surface_compatibility_script"]).exists()
    assert manifest["last_frozen_surface_compatibility_check"] == "2026-05-21"
    for fixture in manifest["frozen_surface_compatibility_fixtures"].values():
        assert (ROOT / fixture).exists(), fixture


def test_public_contract_manifest_examples_are_local_and_existing():
    manifest = _load_manifest()
    for item in manifest["examples"]:
        assert (ROOT / item["path"]).exists(), item["path"]
        assert item["requires_network"] is False
        assert item["requires_external_solver"] is False
        assert item["requires_external_llm"] is False
        assert item["requires_proprietary_solver"] is False


def test_public_contract_manifest_adapters_match_registry_and_cli():
    manifest = _load_manifest()
    manifest_names = {item["name"] for item in manifest["adapters"]}
    registry_names = {metadata.tool_name for metadata in list_adapters()}
    assert manifest_names == registry_names == {"meep", "mpb", "gmsh", "elmer", "optiland"}
    assert all(item["requires_external_solver_by_default"] is False for item in manifest["adapters"])

    result = subprocess.run(
        ["optical-spec", "adapter-list", "--json"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    cli_names = {item["tool_name"] for item in json.loads(result.stdout)["adapters"]}
    assert cli_names == manifest_names


def test_public_contract_manifest_non_goals_keep_claims_conservative():
    manifest = _load_manifest()
    non_goals = set(manifest["non_goals"])
    assert "production-grade physical validation" in non_goals
    assert "formal convergence proof" in non_goals
    assert "default external solver execution" in non_goals
    assert "default external LLM requirement" in non_goals
    assert "default proprietary solver dependency" in non_goals


def test_public_contract_manifest_classifies_every_local_api_endpoint():
    manifest = _load_manifest()
    routes = {
        route.path
        for route in app.routes
        if getattr(route, "path", "").startswith("/api")
    }
    classified: dict[str, str] = {}
    for key in [
        "frozen_surface",
        "candidate_stable_surface",
        "preview_surface",
        "maintainer_governance_surface",
        "non_contract_surface",
    ]:
        assert key in manifest
        assert manifest[key]["rationale"]
        assert manifest[key]["classification_policy_doc"] == (
            "docs/api_surface_classification.md"
        )
        for endpoint in manifest[key]["api_endpoints"]:
            assert endpoint not in classified, endpoint
            classified[endpoint] = key

    assert set(classified) == routes
    assert manifest["frozen_surface"]["api_endpoints"] == []
    assert "optical-spec console script" in manifest["frozen_surface"]["items"]
    assert "adapter-list --json top-level shape" in manifest["frozen_surface"]["items"]
    assert "workflow-plan --json top-level shape" in manifest["frozen_surface"]["items"]
    assert "/api/backend-validation-maturity" in manifest["preview_surface"]["api_endpoints"]
    assert "/api/backend-evidence-summary" in manifest["maintainer_governance_surface"]["api_endpoints"]
    assert "/api/health" in manifest["candidate_stable_surface"]["api_endpoints"]
    assert manifest["promotion_review_result"] == "no_new_frozen_promotions"
    for endpoint in manifest["preview_surface"]["api_endpoints"]:
        assert endpoint not in manifest["frozen_surface"]["api_endpoints"]
    for endpoint in manifest["maintainer_governance_surface"]["api_endpoints"]:
        assert endpoint not in manifest["frozen_surface"]["api_endpoints"]
