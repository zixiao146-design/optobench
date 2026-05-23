# v1.0 Final Blocker Register

This register separates final v1.0 blockers from soft decisions, deferred
items, and evidence already stable enough for maintainer review.

## Hard Blockers

- Explicit `v1.0.0` approval is not granted.
- PyPI decision is not granted.
- Final version is not set to `1.0.0`.
- Final v1.0.0 release notes are not prepared.
- Final release verification has not been run.
- `v1.0.0` tag is absent.

## Soft Blockers

- TestPyPI latest-version decision remains open.
- Frontend/demo polish decision remains optional.
- Post-rc8 observation period may continue through rc9.
- PyPI publication timing remains open.
- Final maintainer review remains required.

## Deferred / Non-blockers

- Elmer Level 3 remains deferred and is not a v1.0 blocker if documented.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- Proprietary solver workflows remain non-default/export-only.
- External LLM remains non-default.
- Production material database remains a non-goal; material records remain
  user-must-verify preview/design-assist data.

## Done / Stable Enough

- Public contract freeze is approved.
- Backend evidence pack and backend capability report are available.
- Optional solver evidence is closed and reviewed for Gmsh, Optiland, Meep,
  and MPB.
- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Validation claim audit is available and passing.
- No-default-solver gates are available and passing.
- Backend evidence invariant checker is available.
- API fixture drift policy is documented.
- Solver evidence immutability policy is documented.

## Review Decision Link

- v1.0 planning package review decision:
  `docs/v1_0_planning_review_decision.md`
- rc9 next-track decision: `docs/rc9_next_track_decision.md`
- Review status: planning package review-ready.
- `v1.0.0` release approval remains not granted.
- PyPI publication approval remains not granted.
- Current package version: `0.9.0rc9`; version switch is approved and
  performed, while v1.0.0 remains not approved.

## Packaging / Dependency / License Guardrails

- Packaging metadata audit: available through
  `python scripts/audit_packaging_metadata.py`.
- Package contents audit: available after local build through
  `python scripts/audit_package_contents.py`.
- Runtime environment audit: available through
  `python scripts/audit_runtime_environment.py`.
- Clean install matrix audit: available after local build through
  `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`.
- Dependency boundary policy: `docs/dependency_boundary_policy.md`.
- PyPI metadata readiness audit: `docs/pypi_metadata_readiness_audit.md`.
- License and attribution audit: `docs/license_and_attribution_audit.md`.
- Runtime compatibility matrix: `docs/runtime_compatibility_matrix.md`.
- Clean install matrix: `docs/clean_install_matrix.md`.
- PyPI remains deferred.
- No upload command is authorized.

## CI / Platform Decision Inputs

- CI coverage decision matrix: `docs/ci_coverage_decision_matrix.md`.
- Python version support policy: `docs/python_version_support_policy.md`.
- Platform support policy: `docs/platform_support_policy.md`.
- CI matrix expansion plan: `docs/ci_matrix_expansion_plan.md`.
- CI coverage status manifest/checker:
  `validation/ci_coverage_status.json` and
  `python scripts/check_ci_coverage_status.py`.
- Current automatic CI coverage is ubuntu-latest / Python 3.11.
- macOS is local maintainer evidence.
- Windows remains deferred / not currently covered.
- Optional solver CI remains disabled.
- Broader CI matrix expansion is not a hard blocker unless maintainers make it
  a release requirement.

## Unified Readiness Evidence

- Unified readiness suite: `scripts/run_rc9_v1_readiness_suite.sh`.
- Evidence index: `docs/rc9_v1_readiness_evidence_index.md`.
- Go/no-go review template: `docs/rc9_v1_go_no_go_review_template.md`.
- Suite review decision: `docs/rc9_v1_readiness_suite_review_decision.md`.
- Current go/no-go status: `docs/rc9_v1_go_no_go_current_status.md`.
- No-skip run record: `docs/rc9_v1_readiness_suite_run_2026-05-22.md`.
- JSON run report: `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`.
- Approval-gated run record: `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`.
- Approval-gated JSON run report: `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`.
- Version-switch approval: `docs/rc9_version_switch_approval_2026-05-22.md`.
- Post-version-switch verification: `docs/rc9_version_switch_verification_2026-05-22.md`.
- Post-version-switch readiness JSON: `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`.
- rc9 release notes draft: `docs/release_notes_v0.9.0rc9.md`.
- rc9 GitHub release draft text: `docs/github_release_draft_v0.9.0rc9.md`.
- rc9 release draft decision packet: `docs/rc9_release_draft_decision_packet.md`.
- rc9 release-draft approval review:
  `docs/rc9_release_draft_approval_review.md`.
- rc9 release draft approval:
  `docs/rc9_release_draft_approval_2026-05-22.md`.
- rc9 release draft approval verification:
  `docs/rc9_release_draft_approval_verification_2026-05-22.md`.
- rc9 tag creation approval:
  `docs/rc9_tag_creation_approval_2026-05-22.md`.
- rc9 manual tag creation packet:
  `docs/rc9_manual_tag_creation_packet.md`.
- rc9 tag creation preflight verification:
  `docs/rc9_tag_creation_preflight_verification_2026-05-22.md`.
- rc9 version-switch preflight checklist:
  `docs/rc9_version_switch_preflight_checklist.md`.
- The suite should be reviewed before future rc9 release draft, PyPI, or v1.0
  decisions, but it does not remove any hard blocker by itself.
- A passing suite is necessary review input, not sufficient release approval.
- The 2026-05-22 no-skip readiness suite run is available as evidence, but it
  does not authorize release, upload, tag/release creation, solver execution,
  publication, or version change.
- The approval-gated 2026-05-22 readiness suite run is available as current
  22-check evidence. The historical archived 2026-05-22 run remains 21-check
evidence. This run does not authorize version switch, automation tag creation,
automation GitHub Release creation/modification, TestPyPI upload, PyPI
publication, solver execution, or v1.0.0.
- The rc9 release draft preparation is approved and recorded, and the draft
  materials are scoped to release draft preparation only. They do not authorize
  automation tag creation, automation GitHub Release creation/modification, TestPyPI upload, PyPI
  publication, solver execution, or v1.0.0.
- The release-draft approval readiness suite run is available as 22-check
  evidence:
  `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`.
- The rc9 release-draft approval review records maintainer approval for release
  draft preparation only.
- The version-switch approval and post-switch verification records are
  available.
- Tag creation approval is recorded for manual maintainer action only; Codex /
  automation must not create or push the tag.
- GitHub Release creation approval is recorded for manual maintainer action
  only; the maintainer manually created and verified the GitHub Release as a
  prerelease, and Codex / automation must not create or modify it.

## rc9 Post-tag Evidence

The `v0.9.0rc9` tag was manually created and verified by the maintainer. This
closes the tag verification evidence item. GitHub Release creation was
approved for manual maintainer action only, and the maintainer manually created
and verified the `v0.9.0rc9` GitHub Release as a prerelease. Upload,
publication, optional solver execution, and v1.0.0 remain not approved.

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
