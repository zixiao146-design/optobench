# rc9 Release Draft Approval Review

This is a maintainer approval review record, not release authorization. It
records the review entry point that led to approved rc9 release draft
preparation from the post-version-switch `0.9.0rc9` package state. Tag
creation approval is now recorded separately for manual maintainer action only;
GitHub Release creation approval is now recorded separately for manual
maintainer action only; this review does not approve automation tag creation,
automation GitHub Release creation, or upload workflows.

## Review Status

- review status: release draft approval granted
- rc9 release draft approval: granted
- version switch approval: granted and performed
- v0.9.0rc9 tag creation: approved for manual maintainer action only
- automation tag creation: not allowed by project policy
- GitHub Release creation: approved for manual maintainer action only
- automation GitHub Release creation: not allowed by project policy
- TestPyPI upload: not approved
- PyPI publication: not approved
- v1.0.0 release approval: not granted

## Current State

- current public prerelease: v0.9.0rc8
- current package version: 0.9.0rc9
- version switch approval record: prepared
- rc9 release draft approval record: prepared
- rc9 tag creation approval record: prepared
- manual tag creation packet: prepared
- manual GitHub Release creation packet: prepared
- v0.9.0rc9 release notes draft: prepared
- GitHub release draft text: prepared
- rc9 release draft decision packet: prepared
- readiness suite run evidence: available
- v0.9.0rc9 tag: manually created and verified by maintainer
- GitHub release: not created
- PyPI: not published
- TestPyPI upload for rc9: not performed

## Reviewed Materials

- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `docs/rc9_release_draft_decision_packet.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/versioning_policy.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/release_readiness_v0.9.0rc9.md`
- `docs/rc9_release_strategy.md`
- `docs/rc9_pypi_publication_decision_review.md`
- `docs/v1_0_final_blocker_register.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `scripts/check_rc9_release_approval_status.py`

## Evidence Summary

- readiness suite: 21 passed / 0 failed / 0 skipped
- approval-gated readiness suite: 22 passed / 0 failed / 0 skipped
- full pytest: 1009 passed / 4 warnings
- build: passed
- package / metadata / runtime / CI / API / backend evidence audits: passed
- make check: passed, docs consistency ready
- release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG CREATED
- NO RELEASE CREATED

## Approval Gate

- Recorded phrase for rc9 release draft approval:
  "I approve preparing the v0.9.0rc9 release draft for optical-spec-agent."
- Required phrase for future version switch:
  "I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9."
- Recorded phrase for manual tag creation approval:
  "I approve creating tag v0.9.0rc9 for optical-spec-agent."
- Recorded phrase for manual GitHub Release creation approval:
  "I approve creating the GitHub release v0.9.0rc9 for optical-spec-agent."
- Required phrase for future TestPyPI upload:
  "I approve TestPyPI upload for optical-spec-agent version 0.9.0rc9."

## Explicit Non-approvals

- Release draft preparation approval is granted by
  `docs/rc9_release_draft_approval_2026-05-22.md`.
- Version switch approval is recorded separately in
  `docs/rc9_version_switch_approval_2026-05-22.md`.
- Tag creation approval is granted for manual maintainer action only by
  `docs/rc9_tag_creation_approval_2026-05-22.md`.
- No automation tag creation is approved by this review.
- GitHub Release creation is approved for manual maintainer action only.
- The GitHub Release was manually created and verified by the maintainer.
- manual GitHub Release approval is recorded as maintainer manual action only.
- No automation GitHub Release creation is approved by this review.
- No automation GitHub Release creation or modification is approved by this
  review.
- No TestPyPI upload is approved by this review.
- No PyPI publication is approved by this review.
- No v1.0.0 release is approved by this review.
- No optional solver execution is approved by this review.

## Boundary

- This review does not authorize upload, automation tag creation,
  automation GitHub Release creation/modification, solver execution,
  publication, or any further version change.
- A passing readiness suite is necessary review input, not sufficient release
  approval.
- Draft release notes and GitHub draft text are future maintainer review input
  only.
- The machine-checkable approval status manifest records the approved version
  switch, approved rc9 release draft preparation, manual tag verification, and
  manual GitHub Release verification; it does not approve upload, automation
  tag creation, automation GitHub Release creation/modification, solver
  execution, publication, or v1.0.0.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Next Safe Action

- Continue maintainer review for upload decisions.
- If the maintainer chooses to proceed with the approved tag, use
  `docs/rc9_manual_tag_creation_packet.md` manually; Codex / automation must
  not create or push the tag.
- If the maintainer chooses to create the approved GitHub Release, use
  `docs/rc9_manual_github_release_creation_packet.md` manually; Codex /
  automation must not run the release commands.
- Wait for explicit maintainer approval phrase before TestPyPI upload, PyPI
  publication, or any further version change.

## Post-tag Verification

The `v0.9.0rc9` tag was manually created and verified by the maintainer after
the manual tag approval packet. Codex / automation did not create or push the
tag.

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

GitHub Release creation is approved for manual maintainer action only. The
maintainer manually created and verified the `v0.9.0rc9` GitHub Release as a
prerelease. Codex / automation did not create or modify it. TestPyPI upload,
PyPI publication, optional solver execution, and v1.0.0 remain not approved.

## Post-GitHub-Release Verification

- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
- `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`

The current GitHub Release body contains draft-only / release-not-created
wording from the draft text. Any correction is manual-only; Codex / automation
must not run `gh release edit` or modify the GitHub Release.
