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

HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}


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


def main() -> int:
    manifest = _load_manifest()
    _validate_contract_version(manifest)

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

    frozen_api = manifest["frozen_surface"].get("api_endpoints", [])
    if frozen_api:
        raise AssertionError(
            "Post-freeze /api endpoints must not be placed in frozen_surface "
            "without an explicit contract update"
        )

    print("API SURFACE CLASSIFICATION PASSED")
    print(f"Classified {len(routes)} /api endpoints")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
