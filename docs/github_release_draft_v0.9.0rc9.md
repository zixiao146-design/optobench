# optical-spec-agent v0.9.0rc9 Release Draft

This file is the GitHub release draft text that was used by the maintainer to
create the `v0.9.0rc9` GitHub Release. The v0.9.0rc9 tag was manually created
and verified by the maintainer, the GitHub Release was manually created and
verified by the maintainer as a prerelease, and no TestPyPI or PyPI upload has
been performed.
rc9 release draft preparation is approved and recorded. Tag creation approval
is recorded for manual maintainer action only; Codex / automation must not
create or push the tag. GitHub Release creation was approved for manual
maintainer action only and performed by the maintainer; Codex / automation did
not create or modify the release. TestPyPI upload, PyPI publication, optional
solver execution, and v1.0.0 remain not approved.

## English Summary

v0.9.0rc9 is a draft candidate after v0.9.0rc8 focused on release-readiness
governance and evidence consolidation. It records the unified rc9/v1 readiness
suite, decision records, go/no-go status, and no-skip readiness suite evidence.
It preserves conservative validation boundaries and does not claim
production-grade physical validation, production-grade solver validation,
formal convergence proof, or optical correctness.

## 中文简介

v0.9.0rc9 是 v0.9.0rc8 之后的候选草案，重点是 readiness governance、
证据链和 suite run evidence，而不是生产级验证声明。该草案记录 unified rc9/v1
readiness suite、decision records、go/no-go status 和 no-skip readiness suite
evidence，并继续保持保守的验证边界。

## Highlights

- Unified readiness runner.
- Readiness evidence index.
- Suite review decision.
- Go/no-go current status.
- No-skip suite run evidence.
- Full readiness suite: 21 passed / 0 failed / 0 skipped.
- No solver, upload, automation tag creation, or automation release creation
  performed.
- Package, runtime, CI, API, and backend evidence audits.
- Public contract and frozen surface compatibility.
- PyPI and v1.0 remain separately gated.
- rc9 release draft preparation is approved and recorded.
- Version switch is approved and performed; tag/release/upload remain
  separately gated.
- Tag creation approval is granted for manual maintainer action only.
- Automation tag creation is not allowed by project policy.
- GitHub Release creation approval is granted for manual maintainer action only.
- Automation GitHub Release creation is not allowed by project policy.
- GitHub Release verification is recorded after manual maintainer creation.
- GitHub Release body correction is manual-only because this draft contained
  release-not-created wording when used as the release body.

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
- NO AUTOMATION TAG CREATED
- NO AUTOMATION RELEASE CREATED
- GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION

## Scope Limitations

- No PyPI publish.
- No TestPyPI upload.
- No automation tag creation.
- No automation GitHub Release creation or modification.
- No production-grade physical validation.
- No production-grade solver validation.
- No formal convergence proof.
- No optical correctness claim.
- External solvers are not run by default.
- External LLMs are not called by default.
- Proprietary solvers are not default dependencies.
- Optional solver evidence is smoke/preflight evidence only.

## Important Note

- v0.9.0rc8 tag remains unchanged.
- v0.9.0rc9 tag creation approval is recorded for manual maintainer action
  only.
- This task history does not create a tag, push a tag, create or modify a
  GitHub Release from automation, upload TestPyPI, or publish PyPI.
- Version is now 0.9.0rc9 after the separate approved version switch.
- `docs/rc9_release_draft_approval_review.md` and
  `docs/rc9_version_switch_preflight_checklist.md` are review inputs only; they
  do not authorize automation tag creation, GitHub release creation,
  TestPyPI upload, PyPI publication, solver execution, or v1.0.0.

## Post-tag Status

The `v0.9.0rc9` tag was manually created and verified by the maintainer. Codex /
automation did not create or push the tag.

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

GitHub Release creation approval is recorded for manual maintainer action only,
and the maintainer manually created and verified the `v0.9.0rc9` GitHub
Release as a prerelease. Because this draft text was used as the release body
while it still contained draft-only wording, the manual body correction packet
is `docs/rc9_manual_github_release_body_correction_packet.md`. TestPyPI upload,
PyPI publication, optional solver execution, and v1.0.0 remain not approved.
