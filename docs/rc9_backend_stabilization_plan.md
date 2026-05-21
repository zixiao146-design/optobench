# rc9 Backend Stabilization Plan

This plan captures backend stabilization priorities for post-v0.9.0rc8
development on `0.9.0rc9.dev0`. It does not authorize a release draft, tag,
GitHub release, TestPyPI upload, or PyPI publication.

## Done / stable enough

- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Optional solver evidence closed for Gmsh, Optiland, Meep, and MPB.
- Backend validation maturity matrix is available.
- Preview boundary policy is available.
- Material provenance and material suitability diagnostics are available.
- Ambiguous requirement matching and missing-input diagnostics are available.
- Backend evidence pack and backend capability report are available.
- Adapter-native golden preview metadata checks are available.

## Needs monitoring

- Validation claim audit must remain green after every readiness update.
- Default no-solver gates must continue to report no solver execution.
- Public contract manifest consistency must stay aligned with package version,
  current public prerelease, and PyPI/TestPyPI status.
- API fixture drift must be caught by `scripts/check_api_fixtures.py`.
- Solver evidence docs must preserve approval/execution/review separation.
- PyPI decision boundaries must remain explicit in publication docs.
- Backend evidence invariants must pass through
  `scripts/check_backend_evidence_invariants.py`.
- API fixture drift rules are documented in `docs/api_fixture_drift_policy.md`.
- Solver evidence history is protected by
  `docs/solver_evidence_immutability_policy.md`.

## Deferred

- Elmer Level 3 remains deferred.
- No production-grade physical validation is claimed.
- No production-grade solver validation is claimed.
- No formal convergence proof is claimed.
- Proprietary solver workflows remain non-default/export-only.

## Future

- Consider frontend evidence surfacing later; no frontend UI is added by this
  backend audit task.
- Broaden material provenance sources only with clear user-verification notes.
- Add more analytic reference cases where they improve preview confidence.
- Add more design domains only when benchmark expectations and limitations are
  defined.
- Expand real solver benchmark evidence only with explicit opt-in approval for
  each run.

## v1.0 decision gates

Use `docs/v1_0_planning_package.md`,
`docs/v1_0_final_blocker_register.md`, `docs/v1_0_pypi_gate.md`,
`docs/rc9_to_v1_0_release_sequence.md`, and
`docs/v1_0_maintainer_approval_checklist.md` before any `v1.0.0` planning or
release approval. Backend stabilization evidence does not authorize PyPI,
TestPyPI, tag creation, GitHub release creation, or production-grade validation
claims.

## rc9 evidence drift guards

Run `python scripts/check_backend_evidence_invariants.py` with the backend
smoke scripts to protect version, release/PyPI state, optional solver evidence,
preview boundary, application benchmark, and API fixture invariants. The checker
does not execute solvers, upload packages, create tags, or create releases.
