# rc9 to v1.0 Release Sequence

This sequence is a planning aid only. It does not create a release draft, tag,
GitHub release, TestPyPI upload, or PyPI publication.

## Possible Sequence

1. Continue `0.9.0rc9.dev0` readiness/backend engineering.
2. Decide whether an rc9 release draft is needed.
3. If needed, prepare a `v0.9.0rc9` release draft.
4. Tag/release rc9 only after explicit maintainer approval.
5. Observe rc9 after publication as a GitHub prerelease if rc9 is created.
6. Decide the PyPI path separately.
7. Prepare a `v1.0.0` release draft only after approval.
8. Run final verification for the exact `v1.0.0` release commit.
9. Tag/release `v1.0.0` only after explicit approval.
10. Publish PyPI only after separate explicit approval.

## Boundaries

- No automatic transition from rc9 to `v1.0.0`.
- No automatic PyPI publication.
- No automatic TestPyPI upload.
- No production-grade validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
- Elmer remains deferred unless a maintainable install and validation route is
  approved later.

## Current review decision

The v1.0 planning package is review-ready according to
`docs/v1_0_planning_review_decision.md`, but `v1.0.0` release approval is not
granted. The selected rc9 next track is `docs/rc9_next_track_decision.md`:
continue backend readiness engineering, with no rc9 release draft, no TestPyPI,
no PyPI, no `v1.0.0` release draft, no tag/release, and no version change
selected.
