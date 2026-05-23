# rc9 / v1.0 Go / No-go Current Status

This document records the current go/no-go state after reviewing the unified
rc9/v1 readiness suite. It is a conservative status record and does not
authorize automation release, upload, tag, version, solver, or publication
actions.

## Current State

- Current GitHub prerelease: v0.9.0rc9
- Previous public prerelease: v0.9.0rc8
- Current package version: 0.9.0rc9
- Version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: manually created and verified by maintainer
- GitHub Release creation approval: granted for manual maintainer action only
- GitHub Release: manually created and verified by maintainer
- GitHub Release body correction: manual-only packet prepared
- Codex / automation GitHub Release creation/modification: not performed
- v1.0.0 tag: not created

## Decision Status

| Decision | Current status | Notes |
|---|---|---|
| Prepare v0.9.0rc9 release draft | Yes / draft preparation approved | Approval is limited to release draft preparation. |
| Upload TestPyPI | No / not approved | No upload command is authorized. |
| Publish PyPI | No / not approved | PyPI publication approval remains not granted. |
| Create v0.9.0rc9 tag | Manually created and verified by maintainer | `docs/rc9_tag_creation_verification_2026-05-22.md` records verification; Codex / automation did not create or push the tag. |
| Create GitHub release | Manually created and verified by maintainer | `docs/rc9_github_release_verification_2026-05-22.md` records verification; Codex / automation did not create or modify the release. |
| Correct GitHub release body | Manual maintainer action only | `docs/rc9_manual_github_release_body_correction_packet.md` records a manual-only correction packet for draft-only wording in the current release body. |
| Switch version to 1.0.0 | No / not approved | `pyproject.toml` and `__version__` are `0.9.0rc9`; no 1.0.0 switch is authorized. |
| Create v1.0.0 release | No / not approved | v1.0.0 release approval is not granted. |
| Run optional solvers | No / not approved | No optional solver execution is authorized. |
| Continue backend readiness engineering | Yes | Current safe next action. |
| Frontend/demo polish | Optional future / not current blocker | Requires separate scope decision if pursued. |
| Use rc9 release draft packet | Evidence input only / not approved | Draft materials are available for future maintainer review. |
| Review rc9 release-draft approval | Done / draft preparation approved | Exact approval phrase is recorded in `docs/rc9_release_draft_approval_2026-05-22.md`. |
| Use rc9 version-switch approval | Done / version switch only | Does not approve release draft, tag, GitHub release, upload, PyPI, solver execution, or v1.0.0. |
| Check rc9 release approval status manifest | Tag manually created and verified | Machine-checkable gate records version switch, rc9 release draft preparation, and maintainer-created tag verification while keeping automation tag creation blocked. |
| Use manual tag creation packet | Manual maintainer action packet only | `docs/rc9_manual_tag_creation_packet.md` lists commands for maintainers; automation must not run them. |
| Use manual GitHub Release creation packet | Completed by maintainer / evidence only | `docs/rc9_manual_github_release_creation_packet.md` listed manual commands; automation did not run them. |
| Record approval-gated readiness suite evidence | Yes / evidence only | Current 22-check evidence is recorded without approving release/upload/tag/version actions. |

## Governance Notes

- readiness suite pass does not equal release approval.
- The 2026-05-22 no-skip readiness suite run is available as evidence.
- A passing run is necessary review input, not sufficient release approval.
- Each release/upload/tag/version action requires separate explicit maintainer approval.
- Tag creation approval is now recorded for manual maintainer action only; the
  tag is not created, and automation tag creation remains prohibited by
  `docs/versioning_policy.md`.
- GitHub Release creation approval is recorded for manual maintainer action
  only; the release was manually created and verified by the maintainer, and
  automation GitHub Release creation/modification remains prohibited by
  `docs/versioning_policy.md`.
- The current GitHub Release body contains draft-only / release-not-created
  wording inherited from `docs/github_release_draft_v0.9.0rc9.md`; body
  correction is manual-only through
  `docs/rc9_manual_github_release_body_correction_packet.md`.
- The current safe next action is backend readiness engineering and evidence review.
- The v0.9.0rc9 release notes draft, GitHub release draft text, and decision
  packet do not authorize automation tag creation, automation GitHub Release creation, TestPyPI
  upload, PyPI publication, solver execution, or v1.0.0.
- The rc9 release-draft approval is recorded for release draft preparation only.
- The version-switch approval is recorded and performed; the preflight
  checklist remains evidence for that completed task.
- The version-switch approval does not approve release draft, tag, GitHub release, upload, PyPI, solver execution, or v1.0.0.
- The rc9 release approval status manifest and checker are included in the
  quality/readiness evidence chain. They now record that the local and remote
  `v0.9.0rc9` tag exists from manual maintainer action.
- The approval-gated 2026-05-22 readiness suite run is available as current
  22-check evidence.
- The historical archived 2026-05-22 run remains 21-check evidence.
- The post-version-switch readiness suite run is available as 22-check
  evidence.
- The release-draft approval readiness suite run is available as 22-check
  evidence.
- These runs do not authorize automation tag creation, automation GitHub Release creation, TestPyPI
  upload, PyPI publication, solver execution, or v1.0.0.
- No automation tag creation, automation GitHub Release creation/modification,
  TestPyPI upload, PyPI publication, solver execution, or v1.0.0 release is
  authorized.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Post-tag Current Status

The `v0.9.0rc9` tag was manually created and verified by the maintainer. Codex /
automation did not create or push the tag.

- Tag verification: `docs/rc9_tag_creation_verification_2026-05-22.md`
- Post-tag readiness evidence:
  `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- Post-tag JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

GitHub Release creation was approved for manual maintainer action only. The
GitHub Release was manually created and verified by the maintainer as a
prerelease. Codex / automation did not create or modify the GitHub Release.
Codex / automation must not create or modify the GitHub Release.

- GitHub Release verification:
  `docs/rc9_github_release_verification_2026-05-22.md`
- GitHub Release creation approval:
  `docs/rc9_github_release_creation_approval_2026-05-22.md`
- Manual GitHub Release creation packet:
  `docs/rc9_manual_github_release_creation_packet.md`
- Manual GitHub Release body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`
- Post-GitHub-release readiness run:
  `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`
- Post-GitHub-release readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`

TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0 remain
not approved.
