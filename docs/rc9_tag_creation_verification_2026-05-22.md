# rc9 Tag Creation Verification - 2026-05-22

This is a maintainer manual tag verification record. It records that the
`v0.9.0rc9` tag was created and pushed by the maintainer, then rechecked by
Codex without creating, moving, deleting, recreating, or pushing any tag.

## Current State

- tag creation method: manual maintainer action
- automation tag creation: not performed
- package version: 0.9.0rc9
- target tag: v0.9.0rc9
- local tag: present
- remote tag: present
- GitHub release: not created
- TestPyPI upload: not performed
- PyPI publication: not published

## Maintainer Command Evidence

- `git tag --list v0.9.0rc9` -> `v0.9.0rc9`
- `git ls-remote --tags origin v0.9.0rc9` -> `47f67674eed7993164943b6edd70fe89c6be86af	refs/tags/v0.9.0rc9`

## Codex Verification

- `git tag --list v0.9.0rc9`: passed
- `git rev-list -n 1 v0.9.0rc9`: passed
- `git ls-remote --tags origin v0.9.0rc9`: passed
- `git ls-remote --tags origin 'v0.9.0rc9^{}'`: passed

## Resolved Tag References

- tagged commit: `e2a981456899973bb9b455aa3a2ce4d7928f5172`
- remote tag object/ref: `47f67674eed7993164943b6edd70fe89c6be86af	refs/tags/v0.9.0rc9`
- remote peeled tag target, if available: `e2a981456899973bb9b455aa3a2ce4d7928f5172	refs/tags/v0.9.0rc9^{}`

## Explicit Non-approvals

- GitHub release approval: not approved
- TestPyPI upload approval: not approved
- PyPI publication approval: not approved
- v1.0.0 release approval: not granted
- optional solver execution approval: not approved
- any further version change: not approved

## Boundary

- This record does not create or modify the tag.
- This record does not delete, move, recreate, or push the tag.
- This record does not create a GitHub release.
- This record does not authorize TestPyPI upload.
- This record does not authorize PyPI publication.
- This record does not authorize optional solver execution.
- This record does not authorize v1.0.0.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Related Evidence

- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_tag_creation_preflight_verification_2026-05-22.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/rc9_release_approval_status.json`
