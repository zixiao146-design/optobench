# rc9 / v1.0 Readiness Suite Review Decision

This document records the review decision for the unified rc9/v1 readiness
suite. It is a release-governance decision record, not a release authorization.

## Current State

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0 tag: not created
- v1.0 planning package: review-ready

## Reviewed Artifacts

- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_go_no_go_review_template.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_decision_packet.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/rc9_pypi_publication_decision_review.md`
- `docs/v1_0_planning_review_decision.md`
- `docs/rc9_next_track_decision.md`

## Review Conclusion

- Readiness suite status: suite accepted as preflight evidence input
- rc9 release draft approval: not granted
- TestPyPI upload approval: not granted
- PyPI publication approval: not granted
- v1.0.0 release approval: not granted
- tag creation approval: not granted
- GitHub release approval: not granted
- version switch to 1.0.0: not approved
- current next track: continue 0.9.0rc9.dev0 backend readiness engineering

## Decision Boundaries

- The readiness suite is evidence collection only.
- A passing suite is necessary review input, not sufficient release approval.
- No upload command is authorized.
- No tag/release command is authorized.
- No solver execution is authorized.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Run Evidence

The 2026-05-22 no-skip readiness suite run is available as evidence in
`docs/rc9_v1_readiness_suite_run_2026-05-22.md` and
`validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`. The run passed
with 21 checks passed, 0 failed, and 0 skipped. This run does not authorize
release, upload, tag/release creation, solver execution, publication, or
version change.

## rc9 Draft Packet Materials

The v0.9.0rc9 release notes draft and GitHub release draft are prepared for
future maintainer review only:

- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_decision_packet.md`

Draft materials do not authorize version switch, tag creation, GitHub release
creation, TestPyPI upload, PyPI publication, solver execution, or v1.0.0.

## Rationale

The unified suite gives maintainers a stable way to review rc9/v1 readiness
evidence across packaging, runtime, CI, API governance, frozen-surface
compatibility, backend evidence invariants, validation claim audits, application
benchmarks, API fixtures, smoke checks, quality gates, and v1.0 planning.
That evidence is useful for future review, but every release, upload, tag,
version, solver, and publication action remains separately gated.

## Recommended Next Track

Continue 0.9.0rc9.dev0 backend readiness engineering and evidence review.
Revisit rc9 release draft, TestPyPI, PyPI, tag/release, and v1.0.0 decisions
only after explicit maintainer approval.
