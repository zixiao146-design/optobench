# rc9 GitHub Release Verification - 2026-05-22

This is a maintainer manual GitHub Release verification record. It records that
the `v0.9.0rc9` GitHub Release was created manually by the maintainer and then
verified with read-only commands. It is not an automation release operation and
does not approve TestPyPI, PyPI, v1.0.0, optional solver execution, or any
further version change.

## Current State

- GitHub Release creation method: manual maintainer action
- automation GitHub Release creation: not performed
- automation GitHub Release modification: not performed
- package version: 0.9.0rc9
- target release: v0.9.0rc9
- target tag: v0.9.0rc9
- local tag: present
- remote tag: present
- GitHub Release: present
- GitHub Release prerelease: true
- GitHub Release URL:
  https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc9
- TestPyPI upload: not performed
- PyPI publication: not published

## Maintainer-Provided Evidence

```text
gh release view v0.9.0rc9
Pre-release • zixiao146-design released this about 7 minutes ago
View on GitHub: https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc9

git tag --list v0.9.0rc9
v0.9.0rc9

git ls-remote --tags origin v0.9.0rc9
47f67674eed7993164943b6edd70fe89c6be86af	refs/tags/v0.9.0rc9
```

## Codex Read-Only Verification

- `git tag --list v0.9.0rc9`: passed
- `git rev-list -n 1 v0.9.0rc9`: passed
- `git ls-remote --tags origin v0.9.0rc9`: passed
- `git ls-remote --tags origin 'v0.9.0rc9^{}'`: passed
- `gh release view v0.9.0rc9`: passed

Verified values:

- tagged commit: `e2a981456899973bb9b455aa3a2ce4d7928f5172`
- remote tag object/ref:
  `47f67674eed7993164943b6edd70fe89c6be86af	refs/tags/v0.9.0rc9`
- remote peeled tag target:
  `e2a981456899973bb9b455aa3a2ce4d7928f5172	refs/tags/v0.9.0rc9^{}`
- GitHub Release URL:
  https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc9
- GitHub Release prerelease: true

## Release Body Follow-Up

The maintainer created the GitHub Release using
`docs/github_release_draft_v0.9.0rc9.md`. As a result, the current GitHub
Release body contains draft-only / release-not-created wording inherited from
that draft. The body should be corrected manually by the maintainer if they
choose to proceed.

Body correction is manual-only:

- body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`
- body correction is manual-only
- Codex / automation must not edit the GitHub Release.
- Codex / automation must not run `gh release edit`.
- Codex / automation must not use the GitHub API to modify the release.

## Explicit Non-Approvals

- TestPyPI upload approval: not approved
- PyPI publication approval: not approved
- v1.0.0 release approval: not granted
- optional solver execution approval: not approved
- any further version change: not approved

## Boundary

- This record does not create or modify the GitHub Release.
- This record does not create, move, delete, recreate, or push a tag.
- This record does not authorize TestPyPI upload.
- This record does not authorize PyPI publication.
- This record does not authorize optional solver execution.
- This record does not authorize v1.0.0.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Related Evidence

- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
