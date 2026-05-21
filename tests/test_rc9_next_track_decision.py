"""rc9 next-track decision checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_next_track_decision_exists_and_selects_backend_readiness():
    path = ROOT / "docs" / "rc9_next_track_decision.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "selected: continue backend readiness engineering",
        "not selected: rc9 release draft",
        "not selected: TestPyPI",
        "not selected: PyPI",
        "not selected: v1.0.0 release draft",
        "not selected: tag/release",
        "not selected: version change",
    ]:
        assert phrase in text


def test_rc9_next_track_decision_keeps_release_boundaries_clear():
    text = (ROOT / "docs" / "rc9_next_track_decision.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "rc9.dev0 just started",
        "v1.0 planning package is review-ready but not release-approved",
        "PyPI is still deferred",
        "Frontend polish is optional future work",
        "Current public prerelease remains v0.9.0rc8",
        "Current main development version remains 0.9.0rc9.dev0",
        "v0.9.0rc9 tag has not been created",
        "v1.0.0 tag has not been created",
        "No production-grade validation claim is made",
        "No formal convergence proof claim is made",
        "No TestPyPI upload is approved",
        "No PyPI publication is approved",
        "docs/api_surface_classification.md",
        "docs/rc9_public_contract_drift_audit.md",
        "docs/api_change_governance.md",
        "docs/api_contract_promotion_workflow.md",
        "scripts/check_v1_0_frozen_surface_compatibility.py",
        "examples/public_contract/",
        "docs/api_contract_promotion_review.md",
        "docs/candidate_api_decision_matrix.md",
        "No endpoint is promoted to frozen",
        "future promotion requires an explicit decision",
        "Preview APIs are not selected for automatic promotion",
    ]:
        assert phrase in text
