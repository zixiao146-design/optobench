# v1.0 Planning Package

This package collects the final maintainer-facing decisions needed before any
`v1.0.0` release approval. It does not prepare a release draft, create a tag,
create a GitHub release, upload TestPyPI, or publish PyPI.

## Current state

- Current public prerelease: v0.9.0rc8
- Current package version: 0.9.0rc9
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: manually created and verified by maintainer
- v1.0.0 tag: not created
- v1.0 public contract freeze: approved

## v1.0-ready evidence

- Public contract freeze is approved for the documented surface.
- CLI/API contract surfaces are guarded by docs, tests, examples, and fixture
  checks.
- Backend evidence pack and backend capability report are available.
- Backend evidence invariant checker is available.
- Backend validation maturity matrix is available.
- Preview boundary policy is available.
- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Optional solver evidence is closed and reviewed for Gmsh, Optiland, Meep,
  and MPB.
- Elmer deferred status is documented and Elmer is not Level 3.
- PyPI remains separately gated.
- No production-grade validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Final decision gates

- v1.0.0 release approval must be explicitly granted.
- PyPI publication decision must be explicitly granted or deferred.
- Version must be switched from `0.9.0rc9.dev0` to `1.0.0` only after approval.
- Final v1.0.0 release notes must be prepared and reviewed.
- Final release verification must be run for the exact release commit.
- Tag creation and GitHub release creation must be approved for `v1.0.0`.
- Post-release status doc must be prepared after release verification.

## Open questions

- Should PyPI remain deferred until after `v1.0.0`?
- Is rc9 intended as another release candidate or only an active development
  branch?
- Should frontend polish remain Phase 2?
- Is Elmer deferred status acceptable for v1.0?
- Should the existing no production-grade validation claim and no formal
  convergence proof claim remain explicit non-goals?

## Recommendation

Do not prepare `v1.0.0` yet. Keep PyPI deferred until an explicit maintainer
decision. Continue `0.9.0rc9` readiness/backend stabilization. Prepare
`v1.0.0` only after maintainer approval for the release goal, version switch,
release notes, final verification, tag creation, GitHub release creation, and
publication path.

## Review decision

The planning package review decision is recorded in
`docs/v1_0_planning_review_decision.md`. The package is review-ready, but
`v1.0.0` release approval is not granted, PyPI publication remains deferred,
TestPyPI upload is not approved, and the current next track is
`0.9.0rc9` backend readiness engineering.

The selected rc9 next track is recorded in `docs/rc9_next_track_decision.md`.
The selected path is to continue backend readiness engineering; rc9 release
draft preparation, TestPyPI upload, PyPI publication, `v1.0.0` release draft
preparation, tag/release creation, and version change are not selected.

## Regression and drift guards

`scripts/check_backend_evidence_invariants.py`,
`docs/backend_evidence_invariants.md`, `docs/api_fixture_drift_policy.md`, and
`docs/solver_evidence_immutability_policy.md` preserve the review-ready v1.0
planning state while rc9 backend engineering continues. They do not approve a
release, upload, tag, solver rerun, or production-grade validation claim.

## Public Contract Drift Guard

- `docs/api_surface_classification.md` separates frozen CLI/schema/adapter/workflow
  surfaces from candidate-stable, preview, maintainer-governance, and
  non-contract surfaces.
- Post-freeze backend APIs are review evidence and frontend-readiness support,
  not automatically full v1.0 frozen API.
- `scripts/check_api_surface_classification.py` must pass before future release
  drafting.

## Added rc9 Compatibility Guard

The v1.0 planning package now includes a frozen surface compatibility guard:
`docs/v1_0_frozen_surface_compatibility.md`,
`examples/public_contract/`, and
`scripts/check_v1_0_frozen_surface_compatibility.py`. Any future v1.0.0 release
must pass this guard, while preview APIs remain non-frozen unless separately
promoted.

## Packaging / dependency / license audit inputs

The v1.0 planning package now includes the rc9 packaging audit inputs:

- Dependency boundary policy: `docs/dependency_boundary_policy.md`
- PyPI metadata readiness audit: `docs/pypi_metadata_readiness_audit.md`
- License and attribution audit: `docs/license_and_attribution_audit.md`
- Packaging metadata audit: `python scripts/audit_packaging_metadata.py`
- Package contents audit after build: `python scripts/audit_package_contents.py`
- Runtime compatibility matrix: `docs/runtime_compatibility_matrix.md`
- Clean install matrix: `docs/clean_install_matrix.md`
- Runtime environment audit: `python scripts/audit_runtime_environment.py`
- Clean install matrix audit after build:
  `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`

These strengthen future PyPI/v1.0 decisions while keeping PyPI deferred, upload
commands unauthorized, external solvers optional, frontend dependencies
separate, and production-grade validation claims out of scope.

## CI/platform compatibility inputs

The v1.0 planning package also includes CI/platform readiness inputs:

- CI/platform compatibility matrix: `docs/ci_platform_compatibility_matrix.md`
- Local-vs-CI verification coverage:
  `docs/local_vs_ci_verification_coverage.md`
- CI safety policy: `docs/ci_safety_policy.md`
- CI workflow audit: `python scripts/audit_ci_workflows.py`

Automatic CI coverage is currently Linux/Python 3.11. macOS evidence is local
maintainer evidence, and Windows coverage is deferred / not currently covered.
No v1.0.0 or PyPI decision should overclaim platform coverage beyond this
recorded evidence.

## CI coverage decision inputs

The planning package now includes the rc9 CI coverage decision package:

- CI coverage decision matrix: `docs/ci_coverage_decision_matrix.md`
- Python version support policy: `docs/python_version_support_policy.md`
- Platform support policy: `docs/platform_support_policy.md`
- CI matrix expansion plan: `docs/ci_matrix_expansion_plan.md`
- CI coverage status manifest: `validation/ci_coverage_status.json`
- CI coverage status checker: `python scripts/check_ci_coverage_status.py`

Current recommendation remains conservative: do not expand the actual CI matrix
yet, do not add Windows/macOS CI jobs yet, keep optional solver CI disabled, and
review platform/Python support explicitly before any future PyPI or `v1.0.0`
decision.

## Unified rc9 / v1.0 readiness suite

The v1.0 planning package now references the unified readiness suite:

- `scripts/run_rc9_v1_readiness_suite.sh`
- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_go_no_go_review_template.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`

The suite runs or references the readiness checks in a stable order so a future
maintainer review can compare rc9 release draft, PyPI, and v1.0 readiness from
one report. It is not a release authorization, PyPI authorization, TestPyPI
authorization, tag/release authorization, solver execution approval, or
`v1.0.0` approval.

The suite review decision accepts the suite as preflight evidence input only.
It does not remove the final decision gates for `v1.0.0`, PyPI, TestPyPI,
tag/release creation, or a version switch to `1.0.0`.
