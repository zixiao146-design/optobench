# rc9 / v1.0 Readiness Evidence Index

This index groups the current rc9 and v1.0 readiness evidence so maintainers
can review the same evidence before any future rc9 release draft, PyPI
decision, or v1.0 planning decision. It is an index only; it does not authorize
release, upload, tag creation, or publication.

## Current State

- Current GitHub prerelease: v0.9.0rc9
- Current public prerelease: v0.9.0rc8
- Previous public prerelease: v0.9.0rc8
- Current package version: 0.9.0rc9
- Version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- rc9 release draft preparation: approved and recorded
- rc9 tag creation approval: granted for manual maintainer action only
- automation tag creation: prohibited by `docs/versioning_policy.md`
- GitHub Release creation approval: granted for manual maintainer action only
- automation GitHub Release creation: prohibited by `docs/versioning_policy.md`
- GitHub Release: manually created and verified by maintainer
- automation GitHub Release creation/modification: not performed
- GitHub Release body correction: manual-only packet prepared
- Release draft preparation approval is recorded.
- release draft preparation as approved.
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: manually created and verified by maintainer
- v1.0.0 tag: not created
- v1.0 planning package: review-ready
- v1.0.0 release approval: not granted

## Evidence Categories

| Category | Primary evidence | Command |
|---|---|---|
| Packaging and metadata | `docs/pypi_metadata_readiness_audit.md`, `docs/dependency_boundary_policy.md`, `docs/license_and_attribution_audit.md` | `python scripts/audit_packaging_metadata.py` |
| Runtime and clean install | `docs/runtime_compatibility_matrix.md`, `docs/clean_install_matrix.md` | `python scripts/audit_runtime_environment.py`; `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh` |
| CI/platform coverage | `docs/ci_platform_compatibility_matrix.md`, `docs/ci_coverage_decision_matrix.md`, `validation/ci_coverage_status.json` | `python scripts/check_ci_coverage_status.py`; `python scripts/audit_ci_workflows.py` |
| API governance | `docs/api_surface_classification.md`, `docs/api_change_governance.md`, `docs/api_contract_promotion_review.md` | `python scripts/check_api_surface_classification.py` |
| Frozen surface compatibility | `docs/v1_0_frozen_surface_compatibility.md`, `examples/public_contract/` | `python scripts/check_v1_0_frozen_surface_compatibility.py` |
| Backend evidence invariants | `docs/backend_evidence_invariants.md`, `docs/backend_evidence_review_pack.md` | `python scripts/check_backend_evidence_invariants.py` |
| Validation claim audit | `docs/preview_boundary_policy.md`, `docs/backend_validation_maturity_matrix.md` | `python scripts/audit_validation_claims.py` |
| Application domain benchmarks | `docs/application_domain_benchmarks.md` | `python scripts/evaluate_application_domain_benchmarks.py` |
| Optional solver evidence | `docs/optional_solver_evidence_summary.md`, `validation/solver_validation_micro_benchmarks.json` | `./scripts/run_optional_solver_micro_benchmarks.sh` |
| API fixtures and smoke | `examples/api/frontend_fixture_manifest.json` | `python scripts/check_api_fixtures.py`; `./scripts/smoke_agent_api.sh` |
| Backend smoke | `docs/backend_capability_report.md`, `docs/backend_evidence_review_pack.md` | `./scripts/smoke_backend_capabilities.sh`; `./scripts/smoke_backend_report.sh`; `./scripts/smoke_backend_evidence_pack.sh` |
| Quality gates | `docs/quality_gates.md`, `docs/packaging_gate.md` | `python -m pytest`; `python -m build`; `python scripts/audit_package_contents.py`; `make check`; `./scripts/run_quality_gates.sh` |
| v1.0 planning | `docs/v1_0_planning_package.md`, `docs/v1_0_planning_review_decision.md` | Review docs and `scripts/run_rc9_v1_readiness_suite.sh` report |
| PyPI gate | `docs/v1_0_pypi_gate.md`, `docs/pypi_publication_readiness_checklist.md` | Review docs; no upload command is authorized |
| Suite review decision | `docs/rc9_v1_readiness_suite_review_decision.md`, `docs/rc9_v1_go_no_go_current_status.md` | Review docs; no release, upload, tag, solver, or version action is authorized |
| Suite run evidence | `docs/rc9_v1_readiness_suite_run_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |
| Approval-gated suite run evidence | `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |
| Post-version-switch suite run evidence | `docs/rc9_version_switch_verification_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |
| rc9 release draft materials | `docs/release_notes_v0.9.0rc9.md`, `docs/github_release_draft_v0.9.0rc9.md`, `docs/rc9_release_draft_decision_packet.md` | Review docs; release draft preparation is approved, but tag/release/upload remain separate |
| rc9 approval review | `docs/rc9_release_draft_approval_review.md`, `docs/rc9_release_draft_approval_2026-05-22.md`, `docs/rc9_release_draft_approval_verification_2026-05-22.md`, `docs/rc9_tag_creation_approval_2026-05-22.md`, `docs/rc9_manual_tag_creation_packet.md`, `docs/rc9_github_release_creation_approval_2026-05-22.md`, `docs/rc9_manual_github_release_creation_packet.md`, `docs/rc9_version_switch_preflight_checklist.md` | Release draft preparation, manual tag approval, and manual GitHub Release approval are recorded; automation tag/release/upload remain unapproved |
| rc9 approval status gate | `validation/rc9_release_approval_status.json`, `docs/rc9_release_approval_status_manifest.md` | `python scripts/check_rc9_release_approval_status.py --json` |
| rc9 manual tag preflight evidence | `docs/rc9_tag_creation_preflight_verification_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |
| rc9 manual GitHub Release preflight evidence | `docs/rc9_github_release_preflight_verification_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_github_release_approval_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_github_release_approval_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |
| rc9 manual GitHub Release verification evidence | `docs/rc9_github_release_verification_2026-05-22.md`, `docs/rc9_manual_github_release_body_correction_packet.md`, `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`, `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json` | `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json ./scripts/run_rc9_v1_readiness_suite.sh` |

Version switch records:

- docs/rc9_version_switch_approval_2026-05-22.md
- docs/rc9_version_switch_verification_2026-05-22.md
- docs/rc9_release_draft_approval_2026-05-22.md
- docs/rc9_release_draft_approval_verification_2026-05-22.md
- docs/rc9_tag_creation_approval_2026-05-22.md
- docs/rc9_manual_tag_creation_packet.md
- docs/rc9_github_release_creation_approval_2026-05-22.md
- docs/rc9_manual_github_release_creation_packet.md
- docs/rc9_github_release_preflight_verification_2026-05-22.md
- docs/rc9_github_release_verification_2026-05-22.md
- docs/rc9_manual_github_release_body_correction_packet.md

## Release Relevance

- rc9 release draft relevance: the suite establishes whether current main is
  internally consistent after the maintainer-approved release draft
  preparation step.
- PyPI relevance: the suite checks package metadata, dependency boundaries,
  runtime state, CI safety, and package contents without publishing.
- v1.0 relevance: the suite checks frozen-surface compatibility, API
  classification, evidence boundaries, and v1.0 planning records.

## Boundaries

- No production-grade validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- No default solver execution is approved.
- No TestPyPI or PyPI upload is approved.
- Tag creation approval is granted for manual maintainer action only.
- No automation tag creation is approved.
- GitHub Release creation approval is granted for manual maintainer action only.
- No automation GitHub Release creation is approved.
- The `v0.9.0rc9` GitHub Release was manually created and verified by the
  maintainer as a prerelease.
- No automation GitHub Release modification is approved.
- The GitHub Release body correction packet is manual-only.
- The unified readiness suite is evidence collection, not release
  authorization.
- The suite review decision accepts the suite as preflight evidence input only.
- The 2026-05-22 no-skip readiness suite run is available as evidence.
- A passing run is necessary review input, not sufficient release approval.
- The go/no-go current status records rc9 release draft preparation as
  approved, while TestPyPI, PyPI, automation tag creation, automation GitHub
  Release creation, `1.0.0` version switch, `v1.0.0` release, and optional
  solver execution remain not approved.
- The v0.9.0rc9 release notes draft and GitHub release draft are prepared for
  the approved release draft preparation scope only.
- Draft materials do not authorize tag creation.
- Draft materials do not authorize automation tag creation, automation GitHub Release creation,
  TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
- Version switch is approved and performed; local dist artifact names now
  verify as `optical_spec_agent-0.9.0rc9-py3-none-any.whl` and
  `optical_spec_agent-0.9.0rc9.tar.gz` after local build.
- The rc9 release-draft approval review has a recorded maintainer approval for
  release draft preparation only.
- The version-switch approval and post-switch verification records are
  available.
- The machine-checkable rc9 approval status gate records the version switch,
  rc9 release draft preparation, manual tag verification, and manual GitHub
  Release verification; automation tag creation, automation GitHub Release
  creation/modification, TestPyPI, PyPI, v1.0.0, and optional solver execution
  remain not granted / not approved.
- The current readiness suite is expected to run 22 checks.
- The current readiness suite includes this approval gate and is expected to
  run 22 checks; the archived 2026-05-22 run remains a historical 21-check
  evidence record.
- The approval-gated 2026-05-22 readiness suite run is available as current
  22-check evidence.
- This run does not authorize version switch, automation tag creation, automation GitHub Release creation, TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
- The post-version-switch readiness suite run is available as 22-check
  evidence.
- The release-draft approval readiness suite run is available as 22-check
  evidence:
  `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`.
- The tag-approval readiness suite run is available as 22-check evidence:
  `validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json`.
- The historical archived 2026-05-22 run remains 21-check evidence.
- These runs do not authorize automation tag creation, automation GitHub Release creation, TestPyPI
  upload, PyPI publication, solver execution, or v1.0.0.

## Post-tag Evidence

- rc9 tag creation verification:
  `docs/rc9_tag_creation_verification_2026-05-22.md`.
- Post-tag readiness run:
  `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`.
- Post-tag readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`.
- The `v0.9.0rc9` tag was manually created and verified by the maintainer.
- Codex / automation did not create or push the tag.
- GitHub Release creation was approved for manual maintainer action only.
- The `v0.9.0rc9` GitHub Release was manually created and verified by the
  maintainer as a prerelease.
- Codex / automation did not create or modify the GitHub Release.
- Manual GitHub Release body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`.
- Post-GitHub-release readiness run:
  `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`.
- Post-GitHub-release readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`.
- The post-GitHub-release readiness suite run is available as 22-check evidence.
- It records that the GitHub Release exists from manual maintainer action and
  that body correction remains manual-only.
- TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0
  remain not approved.
