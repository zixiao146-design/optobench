"""rc9/v1 readiness evidence index checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_v1_readiness_evidence_index_docs_exist_and_list_categories():
    for name in [
        "rc9_v1_readiness_evidence_index.md",
        "rc9_v1_readiness_evidence_index.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "Current public prerelease: v0.9.0rc8",
            "Current package version: 0.9.0rc9",
            "Packaging and metadata",
            "Runtime and clean install",
            "CI/platform coverage",
            "API governance",
            "Frozen surface compatibility",
            "Backend evidence invariants",
            "Validation claim audit",
            "Application domain benchmarks",
            "Optional solver evidence",
            "API fixtures and smoke",
            "Quality gates",
            "v1.0 planning",
            "PyPI gate",
            "Suite review decision",
            "Suite run evidence",
            "Approval-gated suite run evidence",
            "Post-version-switch suite run evidence",
            "Release draft preparation approval is recorded",
            "rc9 tag creation approval: granted for manual maintainer action only",
            "rc9 release draft materials",
            "rc9 approval review",
            "rc9 approval status gate",
            "rc9 manual tag preflight evidence",
            "Post-tag Evidence",
            "Post-tag readiness JSON",
        ]:
            assert phrase in text


def test_rc9_v1_readiness_evidence_index_records_commands_relevance_and_boundaries():
    text = (ROOT / "docs" / "rc9_v1_readiness_evidence_index.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "python scripts/audit_packaging_metadata.py",
        "python scripts/audit_runtime_environment.py",
        "python scripts/check_ci_coverage_status.py",
        "python scripts/check_api_surface_classification.py",
        "python scripts/check_v1_0_frozen_surface_compatibility.py",
        "python scripts/check_backend_evidence_invariants.py",
        "python scripts/audit_validation_claims.py",
        "python scripts/evaluate_application_domain_benchmarks.py",
        "./scripts/run_optional_solver_micro_benchmarks.sh",
        "python scripts/check_api_fixtures.py",
        "./scripts/smoke_agent_api.sh",
        "python -m pytest",
        "python -m build",
        "make check",
        "rc9 release draft relevance",
        "PyPI relevance",
        "v1.0 relevance",
        "No production-grade validation is claimed",
        "No formal convergence proof is claimed",
        "No optical correctness claim is made",
        "No default solver execution is approved",
        "No TestPyPI or PyPI upload is approved",
        "Tag creation approval is granted for manual maintainer action only",
        "No automation tag creation is approved",
        "GitHub Release creation approval is granted for manual maintainer action only",
        "No automation GitHub Release creation is approved",
        "docs/rc9_v1_readiness_suite_review_decision.md",
        "docs/rc9_v1_go_no_go_current_status.md",
        "docs/rc9_v1_readiness_suite_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_2026-05-22.json",
        "docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json",
        "docs/release_notes_v0.9.0rc9.md",
        "docs/github_release_draft_v0.9.0rc9.md",
        "docs/rc9_release_draft_decision_packet.md",
        "docs/rc9_release_draft_approval_review.md",
        "docs/rc9_version_switch_preflight_checklist.md",
        "docs/rc9_version_switch_approval_2026-05-22.md",
        "docs/rc9_version_switch_verification_2026-05-22.md",
        "docs/rc9_release_draft_approval_2026-05-22.md",
        "docs/rc9_release_draft_approval_verification_2026-05-22.md",
        "docs/rc9_tag_creation_approval_2026-05-22.md",
        "docs/rc9_manual_tag_creation_packet.md",
        "docs/rc9_github_release_creation_approval_2026-05-22.md",
        "docs/rc9_manual_github_release_creation_packet.md",
        "docs/rc9_github_release_preflight_verification_2026-05-22.md",
        "docs/rc9_github_release_verification_2026-05-22.md",
        "docs/rc9_manual_github_release_body_correction_packet.md",
        "docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md",
        "docs/rc9_tag_creation_preflight_verification_2026-05-22.md",
        "docs/rc9_tag_creation_verification_2026-05-22.md",
        "docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md",
        "validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json",
        "validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json",
        "validation/rc9_release_approval_status.json",
        "docs/rc9_release_approval_status_manifest.md",
        "python scripts/check_rc9_release_approval_status.py --json",
        "preflight evidence input only",
        "The 2026-05-22 no-skip readiness suite run is available as evidence",
        "A passing run is necessary review input, not sufficient release approval",
        "Draft materials do not authorize tag creation",
        "local dist artifact names now",
        "release draft preparation as approved",
        "manual tag approval",
        "tag was manually created and verified by the maintainer",
        "Codex / automation did not create or push the tag",
        "post-GitHub-release readiness suite run is available as 22-check evidence",
        "GitHub Release exists from manual maintainer action",
        "post-switch verification records are",
        "release-draft approval readiness suite run is available as 22-check",
        "expected to run 22 checks",
        "archived 2026-05-22 run remains a historical 21-check",
        "approval-gated 2026-05-22 readiness suite run is available as current",
        "historical archived 2026-05-22 run remains 21-check evidence",
        "This run does not authorize version switch, automation tag creation, automation GitHub Release",
        "optional solver",
    ]:
        assert phrase in text
