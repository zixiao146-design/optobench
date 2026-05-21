#!/usr/bin/env python3
"""Check that every local Agent API endpoint has a contract classification."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from optical_spec_agent.api.app import app


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "docs" / "public_contract_manifest.json"

CLASSIFICATION_KEYS = (
    "frozen_surface",
    "candidate_stable_surface",
    "preview_surface",
    "maintainer_governance_surface",
    "non_contract_surface",
)

GOVERNANCE_METADATA = {
    "manifest_version": "public_contract_manifest.v0.2",
    "last_classification_audit": None,
    "classification_policy_doc": "docs/api_surface_classification.md",
    "change_governance_policy_doc": "docs/api_change_governance.md",
    "promotion_workflow_doc": "docs/api_contract_promotion_workflow.md",
    "promotion_review_doc": "docs/api_contract_promotion_review.md",
    "candidate_api_decision_matrix_doc": "docs/candidate_api_decision_matrix.md",
    "promotion_readiness_checklist_doc": "docs/api_promotion_readiness_checklist.md",
    "promotion_decision_template_doc": (
        "docs/api_change_requests/api_contract_promotion_decision_template.md"
    ),
    "last_promotion_review": "2026-05-21",
    "promotion_review_result": "no_new_frozen_promotions",
    "deprecation_policy_doc": "docs/api_deprecation_policy.md",
    "endpoint_addition_checklist_doc": "docs/api_endpoint_addition_checklist.md",
    "change_request_template_doc": (
        "docs/api_change_requests/api_surface_classification_change_template.md"
    ),
}

HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
PREVIEW_OR_GOVERNANCE_PREFIXES = (
    "/api/application-",
    "/api/adapter-native-",
    "/api/backend-",
    "/api/design-",
    "/api/materials",
    "/api/optical-language",
    "/api/optics/",
    "/api/readiness",
    "/api/tool-capabilities",
    "/api/validation-evidence",
)


def _load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _api_routes() -> dict[str, list[str]]:
    routes: dict[str, list[str]] = {}
    for route in app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/api"):
            continue
        methods = sorted(HTTP_METHODS.intersection(getattr(route, "methods", set())))
        if methods:
            routes[path] = methods
    return dict(sorted(routes.items()))


def _classified_endpoints(manifest: dict[str, Any]) -> dict[str, str]:
    classified: dict[str, str] = {}
    duplicates: list[str] = []
    for key in CLASSIFICATION_KEYS:
        section = manifest.get(key)
        if not isinstance(section, dict):
            raise AssertionError(f"Missing classification section: {key}")
        endpoints = section.get("api_endpoints", [])
        if not isinstance(endpoints, list):
            raise AssertionError(f"{key}.api_endpoints must be a list")
        for endpoint in endpoints:
            if endpoint in classified:
                duplicates.append(endpoint)
            classified[endpoint] = key
    if duplicates:
        raise AssertionError(
            "API endpoints appear in multiple classification buckets: "
            + ", ".join(sorted(set(duplicates)))
        )
    return classified


def _validate_contract_version(manifest: dict[str, Any]) -> None:
    api_contract = manifest.get("api_contract_version")
    if not isinstance(api_contract, dict):
        raise AssertionError("Missing api_contract_version section")
    if api_contract.get("current") != "0.1":
        raise AssertionError("api_contract_version.current must remain 0.1")
    status = str(api_contract.get("status", "")).lower()
    if "candidate" not in status or "not full v1.0 frozen" not in status:
        raise AssertionError(
            "api_contract_version.status must state candidate / not full v1.0 frozen"
        )


def _validate_governance_metadata(manifest: dict[str, Any]) -> None:
    for key, expected in GOVERNANCE_METADATA.items():
        value = manifest.get(key)
        if not value:
            raise AssertionError(f"Missing governance metadata field: {key}")
        if expected is not None and value != expected:
            raise AssertionError(f"{key} must be {expected}")
        if key.endswith("_doc") or key.endswith("_template_doc"):
            doc_path = ROOT / str(value)
            if not doc_path.exists():
                raise AssertionError(f"Governance document does not exist: {value}")


def _validate_classification_sections(manifest: dict[str, Any]) -> None:
    for key in CLASSIFICATION_KEYS:
        section = manifest.get(key)
        if not isinstance(section, dict):
            raise AssertionError(f"Missing classification section: {key}")
        if not section.get("description"):
            raise AssertionError(f"{key} must include a description")
        if not section.get("rationale"):
            raise AssertionError(f"{key} must include a rationale")
        policy_doc = section.get("classification_policy_doc")
        if policy_doc != "docs/api_surface_classification.md":
            raise AssertionError(
                f"{key}.classification_policy_doc must reference "
                "docs/api_surface_classification.md"
            )


def _validate_frozen_does_not_capture_preview(manifest: dict[str, Any]) -> None:
    frozen_api = manifest["frozen_surface"].get("api_endpoints", [])
    if frozen_api:
        raise AssertionError(
            "Post-freeze /api endpoints must not be placed in frozen_surface "
            "without an explicit contract update"
        )
    forbidden = [
        endpoint
        for endpoint in frozen_api
        if endpoint.startswith(PREVIEW_OR_GOVERNANCE_PREFIXES)
    ]
    if forbidden:
        raise AssertionError(
            "Known preview/governance paths cannot be frozen automatically: "
            + ", ".join(sorted(forbidden))
        )


def _validate_promotion_review(manifest: dict[str, Any]) -> None:
    if manifest.get("promotion_review_result") != "no_new_frozen_promotions":
        raise AssertionError(
            "promotion_review_result must record no_new_frozen_promotions"
        )
    frozen_api = set(manifest["frozen_surface"].get("api_endpoints", []))
    preview_api = set(manifest["preview_surface"].get("api_endpoints", []))
    governance_api = set(
        manifest["maintainer_governance_surface"].get("api_endpoints", [])
    )
    leaked = sorted(frozen_api.intersection(preview_api | governance_api))
    if leaked:
        raise AssertionError(
            "Preview/governance endpoints cannot also be frozen: "
            + ", ".join(leaked)
        )
    for key in ("preview_surface", "maintainer_governance_surface"):
        section = manifest[key]
        if not section.get("rationale") or not section.get(
            "classification_policy_doc"
        ):
            raise AssertionError(f"{key} must keep rationale and docs references")


def main() -> int:
    manifest = _load_manifest()
    _validate_contract_version(manifest)
    _validate_governance_metadata(manifest)
    _validate_classification_sections(manifest)

    routes = _api_routes()
    classified = _classified_endpoints(manifest)
    missing = sorted(set(routes) - set(classified))
    stale = sorted(set(classified) - set(routes))

    if missing or stale:
        if missing:
            print("Unclassified API endpoints:", file=sys.stderr)
            for endpoint in missing:
                print(f"- {endpoint}", file=sys.stderr)
        if stale:
            print("Classified endpoints not found in FastAPI routes:", file=sys.stderr)
            for endpoint in stale:
                print(f"- {endpoint}", file=sys.stderr)
        return 1

    _validate_frozen_does_not_capture_preview(manifest)
    _validate_promotion_review(manifest)

    print("API SURFACE CLASSIFICATION PASSED")
    print("API CHANGE GOVERNANCE CHECKS PASSED")
    print("API CONTRACT PROMOTION REVIEW PASSED")
    print(f"Classified {len(routes)} /api endpoints")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
