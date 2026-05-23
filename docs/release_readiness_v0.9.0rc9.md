# v0.9.0rc9 Development Readiness

This document tracks post-v0.9.0rc8 development readiness on `main`. It is not
a release draft, tag, GitHub release, TestPyPI upload, PyPI publication, or
v1.0.0 release authorization.

## Baseline

- Current public prerelease: v0.9.0rc8
- v0.9.0rc8 release URL:
  https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc8
- v0.9.0rc8 target commit: e9b219863026665dcf59c52a4dc29205eb1e15f4
- Current package version: 0.9.0rc9
- Version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- v0.9.0rc9 tag: manually created and verified by maintainer
- v0.9.0rc9 tag creation approval: granted for manual maintainer action only
- automation tag creation: not allowed by project policy
- GitHub Release creation approval: granted for manual maintainer action only
- automation GitHub Release creation: not allowed by project policy
- GitHub Release: manually created and verified by maintainer as prerelease
- automation GitHub Release creation/modification: not performed
- GitHub Release body correction: manual-only packet prepared
- v1.0.0 tag: not created
- PyPI: not published
- TestPyPI uploaded and verified only for 0.9.0rc6.dev0
- TestPyPI upload for 0.9.0rc9: not performed
- PyPI publication approval: not granted

## Why Main Moved To 0.9.0rc9

v0.9.0rc8 is already a published GitHub prerelease. Post-release commits on
`main` should not keep building as 0.9.0rc8. The approved switch to 0.9.0rc9
marks the rc9 candidate package version. 0.9.0rc9 is not a GitHub Release until
tag/release approval is granted and performed.

## v0.9.0rc9 Development Goals

- Continue v1.0 readiness/backend engineering.
- Review whether rc8 backend evidence is enough for a future PyPI decision.
- Keep the v1.0 public contract freeze stable.
- Keep quality gates passing.
- Keep TestPyPI and PyPI publication boundaries explicit.
- Keep the open-source-solver-first strategy.
- Keep proprietary solvers non-default/export-only.
- Keep external solver and external LLM use optional.
- Continue validation maturity work without overclaiming physical correctness.
- Keep Elmer deferred unless a maintainable install route exists.
- Decide whether backend evidence should be surfaced in the frontend later.
- Decide whether to prepare a v1.0.0 planning package later.

## Required Checks Before A Future v0.9.0rc9 Release Draft

- `project.version` is 0.9.0rc9.
- `__version__` must match.
- Validation claim audit passed.
- Application domain benchmarks passed.
- Optional solver wrapper default no-execute passed.
- Backend evidence smoke passed.
- TestPyPI no-upload preflight passed.
- Quality gates passed.
- `smoke_release.sh` passed.
- Wheel smoke passed.
- `pytest` passed.
- `python -m build` passed.
- `make check` passed.
- rc9 release approval status gate passed.
- rc9 release draft preparation is approved and recorded.
- rc9 tag creation approval is recorded for manual maintainer action only.
- `docs/rc9_manual_tag_creation_packet.md` is reviewed by the maintainer before
  any manual tag command.
- CLI examples passed.
- E2E examples passed.
- Dist filenames must contain 0.9.0rc9.
- Release draft notes must exist.
- v0.9.0rc9 tag must be verified as manually created by the maintainer before
  any GitHub Release action is considered.
- GitHub Release creation approval and verification must remain recorded as
  maintainer manual action only.
- GitHub Release body correction must remain manual-only if the maintainer
  updates the current body text.
- PyPI/TestPyPI decision must be explicit.

## Release Draft Materials

- Release notes draft: `docs/release_notes_v0.9.0rc9.md`.
- GitHub release draft text: `docs/github_release_draft_v0.9.0rc9.md`.
- Decision packet: `docs/rc9_release_draft_decision_packet.md`.
- Approval review: `docs/rc9_release_draft_approval_review.md`.
- Release draft approval:
  `docs/rc9_release_draft_approval_2026-05-22.md`.
- Release draft approval verification:
  `docs/rc9_release_draft_approval_verification_2026-05-22.md`.
- Version-switch preflight checklist:
  `docs/rc9_version_switch_preflight_checklist.md`.
- Approval status manifest: `validation/rc9_release_approval_status.json`.
- Approval status checker: `scripts/check_rc9_release_approval_status.py`.
- Approval status doc: `docs/rc9_release_approval_status_manifest.md`.
- Tag creation approval:
  `docs/rc9_tag_creation_approval_2026-05-22.md`.
- Manual tag creation packet: `docs/rc9_manual_tag_creation_packet.md`.
- GitHub Release creation approval:
  `docs/rc9_github_release_creation_approval_2026-05-22.md`.
- Manual GitHub Release creation packet:
  `docs/rc9_manual_github_release_creation_packet.md`.
- GitHub Release preflight verification:
  `docs/rc9_github_release_preflight_verification_2026-05-22.md`.
- GitHub Release verification:
  `docs/rc9_github_release_verification_2026-05-22.md`.
- Manual GitHub Release body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`.
- The v0.9.0rc9 release notes draft and GitHub release draft are prepared for
  future maintainer review only.
- Draft materials do not authorize version switch, automation tag creation,
  automation GitHub Release creation, TestPyPI upload, PyPI publication, solver
  execution, or v1.0.0.
- Local dist artifact names are verified as
  `optical_spec_agent-0.9.0rc9-py3-none-any.whl` and
  `optical_spec_agent-0.9.0rc9.tar.gz` after local build; artifacts are not
  committed or uploaded.
- The rc9 release-draft approval review is complete for release draft
  preparation only.
- The version-switch approval and post-switch verification records are
  available.
- The machine-checkable approval status manifest records the version switch,
  rc9 release draft preparation, manual tag verification, and manual GitHub
  Release verification; it does not authorize automation tag creation,
  automation GitHub Release creation/modification, upload, or publication.

## Non-goals

- Do not publish PyPI now.
- Do not upload TestPyPI now.
- Do not create the v0.9.0rc9 tag from automation.
- Do not create the v1.0.0 tag now.
- Do not claim production-grade physical validation.
- Do not claim production-grade solver validation.
- Do not claim formal convergence proof.
- Do not claim optical correctness.
- Do not require an external solver or external LLM by default.
- Do not require a proprietary solver by default.

## Evidence Carried Forward

- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Optional solver evidence closed for Gmsh, Optiland, Meep, and MPB.
- Elmer remains deferred and not Level 3.
- Backend validation maturity matrix is available.
- Preview boundary policy is available.
- Validation claim audit is available.
- Backend evidence pack and backend capability report are available.
- PyPI remains unpublished and PyPI publication approval remains not granted.

## rc9 / v1.0 Readiness Suite Evidence

- No-skip run record: `docs/rc9_v1_readiness_suite_run_2026-05-22.md`.
- JSON report: `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`.
- Result: 21 passed / 0 failed / 0 skipped.
- Approval-gated run record: `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`.
- Approval-gated JSON report: `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`.
- Approval-gated result: 22 passed / 0 failed / 0 skipped.
- Post-version-switch run record:
  `docs/rc9_version_switch_verification_2026-05-22.md`.
- Post-version-switch JSON report:
  `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`.
- Post-version-switch result: 22 passed / 0 failed / 0 skipped.
- Release-draft approval JSON report:
  `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`.
- Release-draft approval result: 22 passed / 0 failed / 0 skipped.
- The 2026-05-22 no-skip readiness suite run is available as evidence.
- Current readiness suite after adding the rc9 approval status gate is expected
  to run 22 checks; the archived 2026-05-22 run remains 21-check evidence.
- The approval-gated 2026-05-22 readiness suite run is available as current
  22-check evidence.
- A passing run is necessary review input, not sufficient release approval.
- These runs do not authorize release, upload, tag/release creation, solver
  execution, publication, or further version change.
- These runs do not authorize tag creation, GitHub release creation, TestPyPI
  upload, PyPI publication, solver execution, or v1.0.0.

## Post-tag Verification Update

The `v0.9.0rc9` tag was manually created and verified by the maintainer.
Codex / automation did not create, push, move, delete, or recreate the tag.

- Tag verification: `docs/rc9_tag_creation_verification_2026-05-22.md`
- Post-tag readiness suite run:
  `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- Post-tag readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

The `v0.9.0rc9` GitHub Release was manually created and verified by the
maintainer as a prerelease. Codex / automation did not create or modify it.
TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0 remain
not approved.

## GitHub Release Manual Approval Update

GitHub Release creation approval is recorded for manual maintainer action only.
The maintainer manually created and verified the `v0.9.0rc9` GitHub Release.
Codex / automation must not create or modify the GitHub Release.

- GitHub Release approval:
  `docs/rc9_github_release_creation_approval_2026-05-22.md`
- Manual GitHub Release packet:
  `docs/rc9_manual_github_release_creation_packet.md`
- Pre-GitHub-release verification:
  `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- GitHub Release verification:
  `docs/rc9_github_release_verification_2026-05-22.md`
- Manual GitHub Release body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`
- Post-GitHub-release readiness run:
  `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`
- Post-GitHub-release readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`

The current GitHub Release body contains draft-only / release-not-created
wording inherited from the draft text; correction is manual-only. TestPyPI
upload, PyPI publication, optional solver execution, and v1.0.0 remain not
approved.
