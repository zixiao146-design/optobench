# rc9 v1.0 Readiness Gap Audit

This audit records the post-v0.9.0rc8 state of `main` and separates v1.0
readiness evidence from release, PyPI, and production-validation decisions.

## Current state

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0 tag: not created
- v1.0 public contract freeze: approved
- Application domain benchmarks: 19 pass / 0 warn / 0 fail
- Optional solver evidence loop closed for Gmsh, Optiland, Meep, and MPB
- Elmer remains deferred and not Level 3

## Stable enough for v1.0 consideration

- CLI/API public contract freeze is approved for the documented surface.
- No-network examples and local API fixtures remain part of the default evidence.
- Backend evidence pack and backend capability report are available.
- Application domain benchmarks cover positive, ambiguous, underconstrained,
  unsupported, and blocked/unsafe requests.
- Material provenance and material-suitability diagnostics are documented.
- Validation maturity boundaries and preview boundary policy are explicit.
- Optional solver smoke evidence exists for Gmsh, Optiland, Meep, and MPB.
- Elmer deferred status is clearly documented and is not upgraded to Level 3.

## Remaining hard blockers

- Explicit v1.0.0 release approval is not granted.
- PyPI publication decision is not granted.
- Final v1.0.0 version is not set.
- Final v1.0.0 release notes are not prepared.
- Final v1.0.0 release verification has not been run.

## Remaining soft blockers

- TestPyPI for the latest version may be optionally repeated or skipped only by
  explicit maintainer decision.
- Frontend/demo polish remains useful but is not a backend blocker.
- Elmer Level 3 remains deferred but non-blocking if the deferral stays
  visible in release notes, scorecards, and readiness docs.
- Additional analytic reference cases may improve confidence but are not a
  prerequisite for maintaining the current preview/design-assist boundary.

## Non-blockers / deferred

- No production-grade physical validation is claimed.
- No production-grade solver validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- Elmer Level 3 remains deferred.
- Proprietary solver integration remains non-default/export-only.
- External LLM usage remains optional and not required by default.
- PyPI publication remains separately gated until explicitly approved.

## Recommendation

Continue rc9.dev0 readiness/backend engineering. Do not prepare v1.0.0 without
separate approval, and review the PyPI decision as its own gate before any
upload command is authorized.

## v1.0 planning package link

The final v1.0 planning package and decision gates are:

- `docs/v1_0_planning_package.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/v1_0_pypi_gate.md`
- `docs/rc9_to_v1_0_release_sequence.md`
- `docs/v1_0_maintainer_approval_checklist.md`

These documents keep the current public prerelease at `v0.9.0rc8`, keep main
at `0.9.0rc9.dev0`, keep PyPI unpublished, keep `v1.0.0` not approved, and
keep no production-grade validation claim and no formal convergence proof claim.

## Planning Review Decision

The v1.0 planning package review decision is recorded in
`docs/v1_0_planning_review_decision.md`: the package is review-ready, but
`v1.0.0` release approval, PyPI publication approval, TestPyPI upload approval,
and v0.9.0rc9 release draft approval are not granted.

The selected rc9 next track is recorded in `docs/rc9_next_track_decision.md`:
continue `0.9.0rc9.dev0` backend readiness engineering. rc9 release draft,
PyPI, TestPyPI, `v1.0.0` release draft, tag/release, and version change are not
selected.

## Evidence Drift Guards

The rc9 backend drift guard package is:

- `scripts/check_backend_evidence_invariants.py`
- `docs/backend_evidence_invariants.md`
- `docs/api_fixture_drift_policy.md`
- `docs/solver_evidence_immutability_policy.md`

These guards keep the current public prerelease, main development version,
optional solver evidence, Elmer deferral, PyPI/TestPyPI state, no-default-solver
behavior, and preview boundary claims synchronized during continued backend
readiness engineering.

## Public Contract Drift Guard

- `docs/api_surface_classification.md` records frozen, candidate-stable,
  preview, maintainer-governance, and non-contract surfaces.
- `docs/rc9_public_contract_drift_audit.md` records the decision not to
  auto-expand the v1.0 frozen contract.
- Preview APIs are useful readiness evidence, but they are not full v1.0 public
  contract unless explicitly promoted.

## CI/platform compatibility gaps

- `docs/ci_platform_compatibility_matrix.md` records automatic Linux/Python 3.11
  CI coverage and keeps Windows coverage deferred / not currently covered.
- `docs/local_vs_ci_verification_coverage.md` records which checks are
  automatic CI versus manual local verification.
- `docs/ci_safety_policy.md` records that automatic CI must not upload
  TestPyPI/PyPI, create tags/releases, or execute optional solvers by default.
- `python scripts/audit_ci_workflows.py` should pass before future rc9/v1.0
  decision work.
