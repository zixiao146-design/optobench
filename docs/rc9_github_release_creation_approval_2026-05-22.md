# rc9 GitHub Release Creation Approval - 2026-05-22

This is the maintainer approval record for GitHub Release creation only.
It does not create or modify a GitHub Release, does not upload packages, and
does not approve PyPI, TestPyPI, v1.0.0, or optional solver execution.

Approval phrase recorded exactly:

> I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent.

## Approval Scope

- GitHub release creation approval: granted for manual maintainer action
- automation GitHub release creation: not allowed by project policy
- package version: 0.9.0rc9
- target release: v0.9.0rc9
- current GitHub prerelease page: v0.9.0rc8
- v0.9.0rc9 tag: manually created and verified by maintainer
- GitHub release: not created by this task
- TestPyPI upload: not performed
- PyPI publication: not published

## Still Not Approved

- TestPyPI upload: not approved
- PyPI publication: not approved
- v1.0.0 release approval: not granted
- optional solver execution: not approved
- any further version change: not approved

## Non-Automation Boundary

- This approval record does not create a GitHub Release.
- This approval record does not create a GitHub release.
- This approval record does not run any release creation command.
- This approval record does not use the GitHub API to create a release.
- This approval record does not authorize TestPyPI upload.
- This approval record does not authorize PyPI publication.
- This approval record does not authorize optional solver execution.
- This approval record does not authorize v1.0.0.
- Codex / automation must not create or modify GitHub Releases in this repo.

## Reviewed Evidence

- `docs/versioning_policy.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

## Required Follow-Up

- update the approval manifest to record manual GitHub Release creation approval;
- rerun the approval checker;
- rerun pytest;
- rerun build and package audits;
- rerun make check;
- rerun the approval-gated readiness suite;
- prepare the manual GitHub Release creation packet for maintainer-only use;
- wait for separate TestPyPI/PyPI approval before any upload or publication.

## Boundary

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
