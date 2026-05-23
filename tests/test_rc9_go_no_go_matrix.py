"""rc9 go/no-go matrix checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_go_no_go_matrix_lists_required_decisions():
    path = ROOT / "docs" / "rc9_go_no_go_matrix.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Prepare v0.9.0rc9 release draft",
        "Publish TestPyPI",
        "Publish PyPI",
        "Prepare v1.0.0 planning package",
        "Create v1.0.0 release",
        "Resume frontend polish",
        "Continue backend hardening",
    ]:
        assert phrase in text


def test_rc9_go_no_go_matrix_records_current_recommendations():
    text = (ROOT / "docs" / "rc9_go_no_go_matrix.md").read_text(encoding="utf-8")

    for phrase in [
        "| Publish PyPI | No |",
        "| Prepare v1.0.0 planning package | Review-ready |",
        "| Create v1.0.0 release | No |",
        "| Continue backend hardening | Yes |",
        "Do not create tag/release",
        "Elmer remains deferred and not Level 3",
        "docs/v1_0_planning_package.md",
        "does not approve `v1.0.0`",
        "docs/v1_0_planning_review_decision.md",
        "docs/rc9_next_track_decision.md",
        "tag creation is approved for manual maintainer action only",
        "automation GitHub Release creation/modification, automation tag creation",
        "Run unified rc9/v1 readiness suite",
        "scripts/run_rc9_v1_readiness_suite.sh",
        "docs/rc9_v1_readiness_suite.md",
        "docs/rc9_v1_readiness_evidence_index.md",
        "docs/rc9_v1_go_no_go_review_template.md",
        "docs/rc9_v1_readiness_suite_review_decision.md",
        "docs/rc9_v1_go_no_go_current_status.md",
        "Record unified suite review decision",
        "Record no-skip suite run evidence",
        "Record approval-gated suite run evidence",
        "Prepare rc9 draft packet materials",
        "Review rc9 release-draft approval",
        "Review rc9 tag creation approval",
        "Review rc9 GitHub Release creation approval",
        "Check rc9 release approval status manifest",
        "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "validation/rc9_release_approval_status.json",
        "scripts/check_rc9_release_approval_status.py",
        "docs/rc9_release_approval_status_manifest.md",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_decision_packet.md",
        "docs/rc9_release_draft_approval_review.md",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "docs/rc9_github_release_creation_approval_2026-05-22.md",
        "docs/rc9_manual_github_release_creation_packet.md",
        "docs/rc9_github_release_preflight_verification_2026-05-22.md",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "docs/rc9_version_switch_preflight_checklist.md",
        "Release draft preparation approved only",
        "version-switch preflight checklist records the completed",
        "approved rc9 release draft preparation",
        "manual tag approval",
        "manual GitHub Release verification",
        "The `v0.9.0rc9` tag was manually created and verified by the maintainer",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "The `v0.9.0rc9` GitHub Release was manually created and verified",
        "No automation tag creation",
        "No automation GitHub Release creation or modification",
        "quality/readiness gates",
        "approval-gated 2026-05-22 readiness suite run is available as current",
        "historical archived 2026-05-22 run remains 21-check evidence",
        "The suite is evidence collection only",
        "A passing",
        "not sufficient release approval",
        "Draft materials do not authorize further version change",
    ]:
        assert phrase in text
