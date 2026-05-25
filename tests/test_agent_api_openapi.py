"""OpenAPI contract tests for the local Agent API."""

from __future__ import annotations

from fastapi.testclient import TestClient
import json
from pathlib import Path

from optical_spec_agent.api.app import app


ROOT = Path(__file__).resolve().parents[1]


def test_agent_api_openapi_includes_agent_endpoints():
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in [
        "/api/health",
        "/api/version",
        "/api/adapters",
        "/api/schema",
        "/api/parse",
        "/api/validate",
        "/api/workflow-plan",
        "/api/adapter-preview",
        "/api/validation-evidence",
        "/api/readiness",
        "/api/materials",
        "/api/materials/{material_id}",
        "/api/materials/suggest",
        "/api/materials/diagnose",
        "/api/materials/user-library/validate",
        "/api/materials/user-library/merge",
        "/api/examples",
        "/api/examples/{example_id}",
        "/api/examples/{example_id}/agent-trace",
        "/api/design-requirements",
        "/api/design-requirements/{template_id}",
        "/api/design-requirements/match",
        "/api/application-domains",
        "/api/application-domains/{domain_id}",
        "/api/application-domains/match",
        "/api/application-domains/{domain_id}/cross-check",
        "/api/application-domain-cross-checks",
        "/api/application-domain-benchmarks",
        "/api/application-domain-benchmarks/{scenario_id}",
        "/api/application-domain-benchmarks/{scenario_id}/evaluate",
        "/api/application-domain-benchmark-results",
        "/api/optical-language/infer",
        "/api/optical-language/diagnose",
        "/api/optical-language/observables/diagnose",
        "/api/optical-language/adapter-mapping",
        "/api/agent-trace",
        "/api/agent-session",
        "/api/tool-capabilities",
        "/api/backend-capability-report",
        "/api/backend-evidence-summary",
        "/api/backend-validation-maturity",
        "/api/design-case-cross-checks",
        "/api/adapter-native-golden-coverage",
        "/api/optics/thin-film",
        "/api/optics/thin-film-spectrum",
        "/api/optics/quarter-wave-ar",
        "/api/optics/paraxial-lens",
        "/api/optics/paraxial-system",
        "/api/optics/two-lens-relay",
        "/api/optics/gaussian-beam",
        "/api/optics/gaussian-beam-series",
        "/api/optics/gaussian-beam-focus",
        "/api/optics/fiber-coupling",
        "/api/optics/polarization-jones",
        "/api/optics/waveguide-estimate",
        "/api/optics/waveguide-sweep",
        "/api/optics/waveguide-single-mode-range",
        "/api/requirements/intake",
        "/api/requirements/review",
        "/api/rag/search",
        "/api/llm/providers",
        "/api/solvers/runtime",
        "/api/solvers/gmsh-smoke/dry-run",
        "/api/solvers/gmsh-smoke/mock",
    ]:
        assert path in paths


def test_agent_api_openapi_uses_response_models_and_excludes_publish_or_run_api():
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.status_code == 200
    openapi = response.json()
    paths = openapi["paths"]
    for path in [
        "/api/health",
        "/api/version",
        "/api/adapters",
        "/api/schema",
        "/api/parse",
        "/api/validate",
        "/api/workflow-plan",
        "/api/adapter-preview",
        "/api/validation-evidence",
        "/api/readiness",
        "/api/materials",
        "/api/materials/{material_id}",
        "/api/materials/suggest",
        "/api/materials/diagnose",
        "/api/materials/user-library/validate",
        "/api/materials/user-library/merge",
        "/api/examples",
        "/api/examples/{example_id}",
        "/api/examples/{example_id}/agent-trace",
        "/api/design-requirements",
        "/api/design-requirements/{template_id}",
        "/api/design-requirements/match",
        "/api/application-domains",
        "/api/application-domains/{domain_id}",
        "/api/application-domains/match",
        "/api/application-domains/{domain_id}/cross-check",
        "/api/application-domain-cross-checks",
        "/api/application-domain-benchmarks",
        "/api/application-domain-benchmarks/{scenario_id}",
        "/api/application-domain-benchmarks/{scenario_id}/evaluate",
        "/api/application-domain-benchmark-results",
        "/api/optical-language/infer",
        "/api/optical-language/diagnose",
        "/api/optical-language/observables/diagnose",
        "/api/optical-language/adapter-mapping",
        "/api/agent-trace",
        "/api/agent-session",
        "/api/tool-capabilities",
        "/api/backend-capability-report",
        "/api/backend-evidence-summary",
        "/api/backend-validation-maturity",
        "/api/design-case-cross-checks",
        "/api/adapter-native-golden-coverage",
        "/api/optics/thin-film",
        "/api/optics/thin-film-spectrum",
        "/api/optics/quarter-wave-ar",
        "/api/optics/paraxial-lens",
        "/api/optics/paraxial-system",
        "/api/optics/two-lens-relay",
        "/api/optics/gaussian-beam",
        "/api/optics/gaussian-beam-series",
        "/api/optics/gaussian-beam-focus",
        "/api/optics/fiber-coupling",
        "/api/optics/polarization-jones",
        "/api/optics/waveguide-estimate",
        "/api/optics/waveguide-sweep",
        "/api/optics/waveguide-single-mode-range",
        "/api/requirements/intake",
        "/api/requirements/review",
        "/api/rag/search",
        "/api/llm/providers",
        "/api/solvers/runtime",
        "/api/solvers/gmsh-smoke/dry-run",
        "/api/solvers/gmsh-smoke/mock",
    ]:
        operation = paths[path]["get"] if "get" in paths[path] else paths[path]["post"]
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        assert "$ref" in schema or "allOf" in schema

    for path in [
        "/api/parse",
        "/api/validate",
        "/api/workflow-plan",
        "/api/adapter-preview",
        "/api/materials/suggest",
        "/api/materials/diagnose",
        "/api/materials/user-library/validate",
        "/api/materials/user-library/merge",
        "/api/design-requirements/match",
        "/api/application-domains/match",
        "/api/optical-language/infer",
        "/api/optical-language/diagnose",
        "/api/optical-language/observables/diagnose",
        "/api/optical-language/adapter-mapping",
        "/api/agent-trace",
        "/api/agent-session",
        "/api/optics/thin-film",
        "/api/optics/thin-film-spectrum",
        "/api/optics/quarter-wave-ar",
        "/api/optics/paraxial-lens",
        "/api/optics/paraxial-system",
        "/api/optics/two-lens-relay",
        "/api/optics/gaussian-beam",
        "/api/optics/gaussian-beam-series",
        "/api/optics/gaussian-beam-focus",
        "/api/optics/fiber-coupling",
        "/api/optics/polarization-jones",
        "/api/optics/waveguide-estimate",
        "/api/optics/waveguide-sweep",
        "/api/optics/waveguide-single-mode-range",
        "/api/requirements/intake",
        "/api/requirements/review",
        "/api/rag/search",
    ]:
        operation = paths[path]["post"]
        assert operation["requestBody"]["content"]["application/json"]["schema"]
        assert "400" in operation["responses"]
        error_schema = operation["responses"]["400"]["content"]["application/json"]["schema"]
        assert error_schema["$ref"].endswith("/ApiErrorResponse")

    schemas = openapi["components"]["schemas"]
    for schema_name in ("VersionResponse", "ReadinessResponse", "ApiErrorResponse"):
        assert "api_contract_version" in schemas[schema_name]["properties"]
    calculator_properties = schemas["OpticalCalculatorResponse"]["properties"]
    assert "quality" in calculator_properties
    assert "warnings" in calculator_properties

    forbidden_api_paths = {
        "/api/workflow-run",
        "/api/solver-run",
        "/api/tag",
        "/api/release",
        "/api/upload",
        "/api/publish",
        "/api/testpypi-upload",
        "/api/pypi-upload",
        "/api/solvers/gmsh-smoke/live",
        "/api/solvers/gmsh-smoke/run",
    }
    assert forbidden_api_paths.isdisjoint(paths)


def test_agent_api_openapi_paths_are_classified_in_public_manifest():
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.status_code == 200
    api_paths = {
        path for path in response.json()["paths"] if path.startswith("/api")
    }
    manifest = json.loads(
        (ROOT / "docs" / "public_contract_manifest.json").read_text(encoding="utf-8")
    )
    classified = set()
    for key in [
        "frozen_surface",
        "candidate_stable_surface",
        "preview_surface",
        "maintainer_governance_surface",
        "non_contract_surface",
    ]:
        classified.update(manifest[key]["api_endpoints"])
    assert classified == api_paths
    assert manifest["frozen_surface"]["api_endpoints"] == []
