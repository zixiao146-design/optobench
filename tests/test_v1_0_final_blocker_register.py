"""v1.0 final blocker register checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_final_blocker_register_has_required_sections():
    path = ROOT / "docs" / "v1_0_final_blocker_register.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "## Hard Blockers",
        "## Soft Blockers",
        "## Deferred / Non-blockers",
        "## Done / Stable Enough",
    ]:
        assert phrase in text


def test_v1_0_final_blocker_register_classifies_key_items():
    text = (ROOT / "docs" / "v1_0_final_blocker_register.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "PyPI decision is not granted",
        "`v1.0.0` tag is absent",
        "TestPyPI latest-version decision remains open",
        "Elmer Level 3 remains deferred",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
        "Public contract freeze is approved",
        "Optional solver evidence is closed and reviewed for Gmsh, Optiland, Meep",
        "No-default-solver gates are available and passing",
        "docs/v1_0_planning_review_decision.md",
        "docs/rc9_next_track_decision.md",
        "planning package review-ready",
        "Current next track: continue `0.9.0rc9.dev0` backend readiness engineering",
    ]:
        assert phrase in text
