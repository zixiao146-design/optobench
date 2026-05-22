"""rc9/v1 readiness suite review decision checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_readiness_suite_review_decision_records_non_approvals():
    path = ROOT / "docs" / "rc9_v1_readiness_suite_review_decision.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "rc9 / v1.0 Readiness Suite Review Decision",
        "suite accepted as preflight evidence input",
        "rc9 release draft approval: not granted",
        "TestPyPI upload approval: not granted",
        "PyPI publication approval: not granted",
        "v1.0.0 release approval: not granted",
        "tag creation approval: not granted",
        "GitHub release approval: not granted",
        "version switch to 1.0.0: not approved",
        "continue 0.9.0rc9.dev0 backend readiness engineering",
        "No upload command is authorized",
        "No tag/release command is authorized",
        "No solver execution is authorized",
        "No production-grade physical validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text


def test_rc9_v1_readiness_suite_review_decision_links_existing_chain():
    text = (
        ROOT / "docs" / "rc9_v1_readiness_suite_review_decision.md"
    ).read_text(encoding="utf-8")

    for phrase in [
        "docs/rc9_v1_readiness_suite.md",
        "docs/rc9_v1_readiness_evidence_index.md",
        "docs/rc9_v1_go_no_go_review_template.md",
        "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_decision_packet.md",
        "docs/v1_0_final_blocker_register.md",
        "docs/rc9_pypi_publication_decision_review.md",
        "docs/v1_0_planning_review_decision.md",
        "docs/rc9_next_track_decision.md",
        "A passing suite is necessary review input, not sufficient release approval",
        "The 2026-05-22 no-skip readiness suite run is available as evidence",
        "21 checks passed, 0 failed, and 0 skipped",
        "No production-grade solver validation claim is made",
        "No optical correctness claim is made",
        "Draft materials do not authorize version switch",
    ]:
        assert phrase in text
