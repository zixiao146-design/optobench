"""v1.0 planning review decision checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_planning_review_decision_exists_and_records_review_ready_status():
    path = ROOT / "docs" / "v1_0_planning_review_decision.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Current public prerelease: v0.9.0rc8",
        "Current package version: 0.9.0rc9",
        "v1.0 planning package status: review-ready",
        "v1.0.0 release approval: not granted",
        "PyPI publication approval: not granted",
        "TestPyPI upload approval: not granted",
        "v0.9.0rc9 release draft preparation: approved and recorded",
        "current next track: continue rc9 readiness/backend engineering",
    ]:
        assert phrase in text


def test_v1_0_planning_review_decision_keeps_boundaries_and_next_step_clear():
    text = (ROOT / "docs" / "v1_0_planning_review_decision.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "Application benchmarks pass 19 / 0 / 0",
        "Optional solver evidence is closed for Gmsh / Optiland / Meep / MPB",
        "Elmer remains deferred and is not Level 3",
        "Backend evidence invariants now guard release/PyPI state",
        "no automation tag creation",
        "no GitHub release",
        "no TestPyPI upload",
        "no PyPI publication",
        "no v1.0.0",
        "No production-grade validation claim is made",
        "No formal convergence proof claim is made",
        "Continue rc9 v1.0 readiness/backend engineering",
        "scripts/check_backend_evidence_invariants.py",
        "docs/api_surface_classification.md",
        "docs/rc9_public_contract_drift_audit.md",
        "docs/api_change_governance.md",
        "docs/api_endpoint_addition_checklist.md",
        "docs/api_contract_promotion_workflow.md",
        "scripts/check_v1_0_frozen_surface_compatibility.py",
        "docs/api_contract_promotion_review.md",
        "docs/candidate_api_decision_matrix.md",
        "no new frozen promotions",
        "Future promotion requires explicit maintainer approval",
        "Preview APIs remain",
        "post-freeze APIs are",
        "unless explicitly promoted",
        "scripts/run_rc9_v1_readiness_suite.sh",
        "docs/rc9_v1_readiness_suite.md",
        "docs/rc9_v1_readiness_evidence_index.md",
        "docs/rc9_v1_go_no_go_review_template.md",
        "docs/rc9_v1_readiness_suite_review_decision.md",
        "docs/rc9_v1_go_no_go_current_status.md",
        "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_decision_packet.md",
        "docs/rc9_release_draft_approval_review.md",
        "docs/rc9_release_draft_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_verification_2026-05-22.md",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "tag was manually created and verified by the maintainer",
        "GitHub Release creation approval was",
        "GitHub Release as a prerelease",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json",
        "docs/rc9_version_switch_preflight_checklist.md",
        "preflight evidence",
        "not sufficient release approval",
        "The 2026-05-22 no-skip readiness suite run is available as evidence",
        "release-draft approval record",
        "does not authorize automation tag creation",
        "release draft preparation approval",
        "completed approved task",
        "The suite can support rc9 release draft, PyPI, TestPyPI, or v1.0 discussions",
    ]:
        assert phrase in text
