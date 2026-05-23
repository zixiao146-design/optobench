# rc9 Release Draft Decision Packet

This is a maintainer review packet for rc9 release draft preparation. Release
draft preparation is approved and recorded. Tag creation approval is recorded
for manual maintainer action only, but this packet is not automation tag
creation, automation GitHub Release creation, TestPyPI upload, PyPI
publication, optional solver execution, or v1.0.0 approval.

## Current State

- current public prerelease: v0.9.0rc8
- current package version: 0.9.0rc9
- version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- rc9 release draft preparation: approved
- tag creation approval: granted for manual maintainer action only
- automation tag creation: not allowed by project policy
- GitHub Release creation approval: granted for manual maintainer action only
- automation GitHub Release creation: not allowed by project policy
- v0.9.0rc9 tag: manually created and verified by maintainer
- GitHub release: not created
- PyPI: not published
- TestPyPI upload for rc9: not performed
- v1.0.0 approval: not granted

## Reviewed Evidence

- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/versioning_policy.md`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`
- `docs/release_readiness_v0.9.0rc9.md`
- `docs/rc9_release_strategy.md`
- `docs/rc9_go_no_go_matrix.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/v1_0_planning_review_decision.md`
- `docs/rc9_pypi_publication_decision_review.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `scripts/check_rc9_release_approval_status.py`

## Draft Materials Prepared

- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_approval_review.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_version_switch_preflight_checklist.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`

The release-draft approval review is complete for release draft preparation
only. The version-switch approval is recorded separately and has been
performed. The approval status manifest is machine-checkable release-draft
approval evidence.
Tag creation approval is recorded for manual maintainer action only; automation
tag creation remains prohibited by `docs/versioning_policy.md`.
GitHub Release creation approval is recorded for manual maintainer action only;
automation GitHub Release creation remains prohibited by
`docs/versioning_policy.md`.

## Verification Evidence

- Readiness suite: 21 passed / 0 failed / 0 skipped.
- Approval-gated readiness suite: 22 passed / 0 failed / 0 skipped.
- Post-version-switch readiness suite: 22 passed / 0 failed / 0 skipped.
- Release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped.
- Full pytest: 1005 passed / 4 warnings.
- Build passed.
- Package, metadata, runtime, CI, API, and backend evidence audits passed.
- `make check` passed after release notes exist.
- rc9 release approval status gate passed with version switch and rc9 release
  draft preparation approved, tag creation manually verified, and GitHub
  Release manually created and verified by the maintainer; upload,
  PyPI/v1.0.0, and optional solver approvals remain not granted or not
  approved.
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG CREATED
- NO RELEASE CREATED

## Open Decisions

- Whether the maintainer will manually correct the GitHub Release body.
- Whether to approve TestPyPI upload.
- Whether to keep PyPI deferred.

## Explicit Non-approvals

- Release draft preparation approval is granted by
  `docs/rc9_release_draft_approval_2026-05-22.md`.
- Version switch is approved and performed by
  `docs/rc9_version_switch_approval_2026-05-22.md`.
- Tag creation is approved for manual maintainer action only.
- No automation tag creation is approved.
- GitHub Release creation is approved for manual maintainer action only.
- The GitHub Release was manually created and verified by the maintainer.
- No automation GitHub Release creation or modification is approved.
- No TestPyPI upload is approved.
- No PyPI publication is approved.
- No v1.0.0 release is approved.
- No optional solver execution is approved.

## Required Approval Phrase

- Recorded rc9 release draft approval:
  "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent."
- Recorded tag creation approval for manual maintainer action:
  "I approve creating tag v0.9.0rc9 for optical-spec-agent."
- Recorded GitHub Release creation approval for manual maintainer action:
  "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent."
- For future TestPyPI upload:
  "I approve TestPyPI upload for optical-spec-agent version 0.9.0rc9."

## Next Safe Action

- Continue backend readiness engineering and maintainer review.
- If the maintainer chooses to proceed with the approved tag, use
  `docs/rc9_manual_tag_creation_packet.md` manually; Codex / automation must
  not create or push the tag.
- Use `docs/rc9_manual_github_release_body_correction_packet.md` manually if
  the maintainer chooses to correct the current GitHub Release body; Codex /
  automation must not run release edit commands.
- Wait for explicit maintainer approval before TestPyPI upload or PyPI
  publication.
- No automation tag creation, automation GitHub Release creation/modification,
  TestPyPI upload, PyPI publication, solver execution, or v1.0.0 release is
  authorized by this packet.

## Post-tag Verification

Tag creation approval has now been completed by manual maintainer action and
verified without automation tag creation:

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

This does not approve automation GitHub Release creation, TestPyPI upload, PyPI
publication, optional solver execution, or v1.0.0.

## Post-GitHub-Release Verification

The `v0.9.0rc9` GitHub Release was manually created and verified by the
maintainer as a prerelease. Codex / automation did not create or modify the
release.

- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
- `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`

The current release body contains draft-only / release-not-created wording from
the draft text. Correction is manual-only and does not approve TestPyPI upload,
PyPI publication, optional solver execution, or v1.0.0.
