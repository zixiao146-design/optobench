"""CI coverage status manifest checks."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ci_coverage_status_manifest_records_current_ci_and_deferred_scope():
    path = ROOT / "validation" / "ci_coverage_status.json"
    assert path.exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "ci_coverage_status.v0.1"
    assert payload["current_public_prerelease"] == "v0.9.0rc8"
    assert payload["main_development_version"] == "0.9.0rc9.dev0"
    assert "ubuntu-latest" in payload["automatic_ci"]["os"]
    assert "3.11" in payload["automatic_ci"]["python_versions"]
    assert "pytest" in payload["automatic_ci"]["checks"]
    assert "not currently covered" in payload["deferred"]["windows"]
    assert "not enabled" in payload["deferred"]["optional_solver_ci"]
    assert payload["no_default_solver_execution"] is True
    assert payload["no_default_upload"] is True
    assert payload["no_default_tag_release"] is True

