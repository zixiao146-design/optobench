# v0.9.0rc9 Release Notes Draft

This is a release notes draft for future maintainer review. It is preparation
only and does not approve a release, upload, tag, GitHub release, publication,
solver execution, or any further version change.

## Current Status

- v0.9.0rc9 release draft approval: granted
- v0.9.0rc9 tag: manually created and verified by maintainer
- v0.9.0rc9 tag creation approval: granted for manual maintainer action only
- automation tag creation: not allowed by project policy
- GitHub release creation approval: granted for manual maintainer action only
- GitHub release: manually created and verified by maintainer as prerelease
- GitHub release body correction: manual-only packet prepared
- TestPyPI upload: not approved / not performed
- PyPI publication: not approved / not published
- version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- v1.0.0 release approval: not granted

## Summary

rc9 consolidates the readiness-governance layer after rc8. The unified rc9/v1
readiness suite exists, the suite review decision exists, and the no-skip suite
run evidence exists with a recorded result of 21 passed / 0 failed / 0 skipped.

Backend evidence, API governance, packaging/runtime audits, CI safety,
frozen-surface compatibility, validation claim audit, application benchmarks,
and no-default solver/upload/tag boundaries are grouped for maintainer review.
The approved version switch from `0.9.0rc9.dev0` to `0.9.0rc9` is complete,
and the `v0.9.0rc9` tag was manually created and verified by the maintainer.
GitHub Release creation was approved for manual maintainer action only, and the
maintainer manually created and verified the `v0.9.0rc9` GitHub Release as a
prerelease. Codex / automation did not create or modify the release. The
current release body still contains draft-only / release-not-created wording
from the draft text, so a manual-only body correction packet is available.
rc9 release draft preparation is approved and recorded in
`docs/rc9_release_draft_approval_2026-05-22.md`; this approval does not create
a tag, create a GitHub release, upload TestPyPI, publish PyPI, execute solvers,
or approve v1.0.0.
Tag creation approval is recorded in
`docs/rc9_tag_creation_approval_2026-05-22.md` for manual maintainer action
only. The manual tag command packet is `docs/rc9_manual_tag_creation_packet.md`;
Codex / automation must not create or push the tag.

## Highlights

- Unified rc9/v1 readiness suite.
- Readiness evidence index.
- Go/no-go review template.
- Readiness suite review decision.
- Current go/no-go status.
- No-skip suite run evidence from 2026-05-22.
- Backend evidence invariants.
- API governance and frozen-surface compatibility.
- Packaging, runtime, and CI safety audits.
- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Optional solver evidence remains documented but non-default.
- PyPI, TestPyPI, tag, release, and v1.0.0 decisions remain separate.
- The rc9 release-draft approval review records release draft preparation
  approval only.
- The rc9 release-draft approval record and verification record are available.
- The version-switch approval and post-switch verification records are
  available.
- Tag creation approval is manual-only; automation tag creation remains
  prohibited.
- GitHub Release creation approval is manual-only; automation GitHub Release
  creation remains prohibited.
- GitHub Release verification is recorded; automation GitHub Release
  modification remains prohibited.
- GitHub Release body correction is manual-only.

## Verification

- Full readiness suite: 21 passed / 0 failed / 0 skipped.
- Approval-gated post-version-switch readiness suite: 22 passed / 0 failed / 0
  skipped.
- Release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped.
- Full pytest: 1005 passed, 4 warnings.
- `python3.11 -m build`: passed.
- Package, metadata, runtime, CI, API, and backend evidence audits: passed.
- `PYTHON=python3.11 make check`: passed after this draft note exists.
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG CREATED
- NO AUTOMATION RELEASE CREATED
- GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION

## Dist Artifacts

Local build verified these v0.9.0rc9 dist artifact names after the approved
version switch:

- `optical_spec_agent-0.9.0rc9-py3-none-any.whl`
- `optical_spec_agent-0.9.0rc9.tar.gz`

Dist artifacts are local verification artifacts only and are not committed or
uploaded.

## Scope Limitations

- No PyPI publish.
- No TestPyPI upload.
- No automation tag creation.
- No automation GitHub Release creation.
- No automation GitHub Release modification.
- No production-grade physical validation.
- No production-grade solver validation.
- No formal convergence proof.
- No optical correctness claim.
- External solvers are not run by default.
- External LLMs are not called by default.
- Proprietary solvers are not default dependencies.
- Optional solver evidence is smoke/preflight evidence only.

## Related Evidence

- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/release_readiness_v0.9.0rc9.md`
- `docs/rc9_release_strategy.md`
- `docs/rc9_release_draft_approval_review.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
- `docs/rc9_version_switch_preflight_checklist.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
- `docs/v1_0_final_blocker_register.md`
- `docs/rc9_pypi_publication_decision_review.md`

## Post-tag Evidence

The `v0.9.0rc9` tag was manually created and verified by the maintainer after
release draft preparation approval. Codex / automation did not create or push
the tag.

GitHub Release creation approval is recorded for manual maintainer action only.
The maintainer manually created and verified the `v0.9.0rc9` GitHub Release as
a prerelease. Codex / automation did not create or modify the GitHub Release.
TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0 remain
not approved.

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`

The GitHub Release body correction packet is manual-only because the current
body was created from draft text. This tag and release verification does not
upload TestPyPI or PyPI, does not approve optional solver execution, and does
not approve v1.0.0.
