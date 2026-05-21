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
