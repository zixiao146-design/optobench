# v1.0 Maintainer Approval Checklist

Use this checklist before any `v1.0.0` release action. Every release,
publication, and versioning decision remains explicit.

## Release Goal

- [ ] Approve the `v1.0.0` release goal.
- [ ] Approve final version switch to `1.0.0`.
- [ ] Approve final release notes.
- [ ] Approve `v1.0.0` tag creation.
- [ ] Approve GitHub release creation.
- [ ] Confirm final verification passed.
- [ ] Confirm post-release status doc will be added after release verification.

## Publication

- [ ] Decide PyPI separately.
- [ ] Decide TestPyPI separately.
- [ ] If PyPI is approved, record the exact approved version and approval
      phrase.
- [ ] Confirm no token is printed, committed, logged, or pasted into chat.

## Validation Scope

- [ ] Confirm no production-grade validation claim is made.
- [ ] Confirm no production-grade solver validation claim is made.
- [ ] Confirm no formal convergence proof claim is made.
- [ ] Confirm no optical correctness claim is made.
- [ ] Confirm Elmer deferred status is acceptable for `v1.0.0`.
- [ ] Confirm optional solver evidence remains smoke evidence only.

## Contract Scope

- [ ] Confirm the public contract freeze remains valid.
- [ ] Confirm CLI/API/schema examples remain aligned with the frozen surface.
- [ ] Confirm default paths do not execute external solvers.
- [ ] Confirm default paths do not call external LLMs.
- [ ] Confirm `scripts/check_v1_0_frozen_surface_compatibility.py` passed.
- [ ] Confirm preview APIs remain non-frozen unless explicitly promoted.

## Current Review Decision

- [x] v1.0 planning package reviewed as review-ready.
- [ ] `v1.0.0` release approval granted.
- [ ] PyPI publication approval granted.
- [ ] TestPyPI upload approval granted.
- [ ] v0.9.0rc9 release draft approval granted.
- [x] Current next track selected: continue `0.9.0rc9.dev0` backend readiness
      engineering.

Decision records:

- `docs/v1_0_planning_review_decision.md`
- `docs/rc9_next_track_decision.md`

## Unified Readiness Review

- [ ] Run or review `scripts/run_rc9_v1_readiness_suite.sh`.
- [ ] Attach or reference the `OSA_READINESS_SUITE_REPORT` JSON report.
- [ ] Review `docs/rc9_v1_readiness_evidence_index.md`.
- [ ] Complete `docs/rc9_v1_go_no_go_review_template.md` for any future rc9,
      PyPI, TestPyPI, or v1.0 decision.
- [ ] Confirm the suite did not authorize release, upload, tag creation,
      GitHub release creation, solver execution, or `v1.0.0` by itself.
