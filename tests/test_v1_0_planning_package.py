"""v1.0 planning package checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_planning_package_records_current_state_and_evidence():
    path = ROOT / "docs" / "v1_0_planning_package.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Current public prerelease: v0.9.0rc8",
        "Current package version: 0.9.0rc9",
        "v0.9.0rc9 tag: manually created and verified by maintainer",
        "PyPI: not published",
        "TestPyPI: only 0.9.0rc6.dev0 uploaded/verified",
        "v1.0 public contract freeze: approved",
        "Application domain benchmarks: 19 pass / 0 warn / 0 fail",
        "Optional solver evidence is closed and reviewed for Gmsh, Optiland, Meep",
        "Elmer deferred status is documented and Elmer is not Level 3",
    ]:
        assert phrase in text


def test_v1_0_planning_package_lists_gates_questions_and_conservative_recommendation():
    text = (ROOT / "docs" / "v1_0_planning_package.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "v1.0.0 release approval must be explicitly granted",
        "PyPI publication decision must be explicitly granted or deferred",
        "Version must be switched from `0.9.0rc9.dev0` to `1.0.0` only after approval",
        "Should PyPI remain deferred until after `v1.0.0`?",
        "Should frontend polish remain Phase 2?",
        "Should the existing no production-grade validation claim and no formal",
        "Do not prepare `v1.0.0` yet",
        "Keep PyPI deferred until an explicit maintainer",
        "Continue `0.9.0rc9` readiness/backend stabilization",
        "docs/v1_0_planning_review_decision.md",
        "The package is review-ready",
        "docs/rc9_next_track_decision.md",
        "The selected path is to continue backend readiness engineering",
    ]:
        assert phrase in text
