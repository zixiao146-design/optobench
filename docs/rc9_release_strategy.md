# rc9 Release Strategy

`0.9.0rc9` is the post-version-switch package version after the verified
`v0.9.0rc8` GitHub prerelease. The `v0.9.0rc9` tag was manually created and
verified by the maintainer; the `v0.9.0rc9` GitHub Release was manually created
and verified by the maintainer as a prerelease. Codex / automation did not
create or modify the tag or GitHub Release.

## Strategy

- Keep main on `0.9.0rc9` while rc9 release-draft preparation proceeds as an
  approved draft-preparation activity.
- rc9 release draft preparation is approved and recorded.
- Tag creation approval is recorded for manual maintainer action only.
- GitHub Release creation is approved for manual maintainer action only.
- GitHub Release creation approval is recorded for manual maintainer action
  only, and the maintainer manually created and verified the release.
- Do not create or push a v0.9.0rc9 tag from Codex / automation.
- Do not create a v0.9.0rc9 tag from automation.
- Do not create or modify a GitHub Release from Codex / automation.
- Keep PyPI publication as a separate decision.
- Keep v1.0.0 planning and release approval as separate decisions.
- Track how rc9 differs from rc8 incrementally in readiness docs.

## Required checks before a future rc9 release draft

- Validation claim audit passed.
- Application benchmarks passed.
- Optional solver wrapper default no-execute passed.
- Backend evidence pack smoke passed.
- Backend capability/report smokes passed.
- Quality gates passed.
- Normal smoke passed.
- Wheel smoke passed.
- Pytest passed.
- `python -m build` passed.
- `make check` passed.
- CLI examples passed.
- Dist filenames now contain `0.9.0rc9` after the approved version switch; the
  local artifacts remain verification-only and are not committed.
- Review `docs/release_notes_v0.9.0rc9.md`,
  `docs/github_release_draft_v0.9.0rc9.md`, and
  `docs/rc9_release_draft_decision_packet.md`.
- Review `docs/rc9_release_draft_approval_review.md` and
  `docs/rc9_version_switch_preflight_checklist.md`.
- Run `python scripts/check_rc9_release_approval_status.py --json` and keep
  `validation/rc9_release_approval_status.json` aligned with the recorded
  version-switch, release-draft approval, and manual tag approval records.
- Review `docs/versioning_policy.md`, `docs/rc9_tag_creation_approval_2026-05-22.md`,
  and `docs/rc9_manual_tag_creation_packet.md`; automation must not run the
  manual tag commands.
- Review `docs/rc9_github_release_creation_approval_2026-05-22.md`,
  `docs/rc9_manual_github_release_creation_packet.md`, and
  `docs/rc9_github_release_verification_2026-05-22.md`; automation must not
  run manual GitHub Release commands or edit the release.
- Review `docs/rc9_manual_github_release_body_correction_packet.md` if the
  maintainer wants to correct the current release body manually.
- The v0.9.0rc9 release notes draft and GitHub release draft are prepared under
  the approved release draft preparation scope only.
- Draft materials do not authorize further version change, automation tag creation,
  automation GitHub Release creation, TestPyPI upload, PyPI publication,
  solver execution, or v1.0.0.
- Final local dist artifact names are verified only after local build; no
  upload is authorized.
- The rc9 release-draft approval is recorded in
  `docs/rc9_release_draft_approval_2026-05-22.md`.
- The release-draft approval verification is recorded in
  `docs/rc9_release_draft_approval_verification_2026-05-22.md`.
- The version-switch approval and post-switch verification records are
  available for maintainer review.

## Non-goals

- No TestPyPI upload now.
- No PyPI publication now.
- No automation tag creation or automation GitHub Release creation/modification
  now.
- No v1.0.0 release now.
- No production-grade physical validation is claimed.
- No formal convergence proof is claimed.
- No external solver or external LLM is required by default.

## v1.0 planning package

Before any transition from rc9 development to `v1.0.0`, review:

- `docs/v1_0_planning_package.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/v1_0_pypi_gate.md`
- `docs/rc9_to_v1_0_release_sequence.md`
- `docs/v1_0_maintainer_approval_checklist.md`

There is no automatic transition from rc9 to `v1.0.0`, no automatic PyPI
publication, no automatic TestPyPI upload, and no production-grade validation
claim.

## Planning review and next track

The v1.0 planning package review decision is recorded in
`docs/v1_0_planning_review_decision.md`. The planning package is review-ready,
but `v1.0.0` remains not approved, PyPI remains deferred, TestPyPI upload is
not approved, and v0.9.0rc9 release draft preparation is approved for draft
preparation only.

The current rc9 next track is recorded in `docs/rc9_next_track_decision.md`:
continue `0.9.0rc9` backend readiness engineering. Do not change version
again, create a tag/release from automation, upload TestPyPI, or publish PyPI
from this decision.

## Unified readiness suite

Future rc9 release-draft discussions should start from the unified readiness
suite:

- `scripts/run_rc9_v1_readiness_suite.sh`
- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_go_no_go_review_template.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `scripts/check_rc9_release_approval_status.py`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`

The suite provides ordered evidence and a concise report, but it is not release
authorization and does not approve TestPyPI, PyPI, automation tag creation,
automation GitHub Release creation/modification, solver execution, version change, or
`v1.0.0`.

The recorded review decision accepts the suite as preflight evidence input only.
The current go/no-go status records rc9 release draft preparation as approved
and tag/GitHub Release creation as manually verified maintainer actions; upload,
publication, automation GitHub Release creation/modification, automation tag
creation, version switch to `1.0.0`, and optional solver execution are not
approved.
The 2026-05-22 no-skip readiness suite run is available as evidence; it does
not authorize release, upload, tag/release creation, solver execution,
publication, or version change.

The approval-gated 2026-05-22 readiness suite run is available as current
22-check evidence. The historical archived 2026-05-22 run remains 21-check
evidence. This run does not authorize version switch, automation tag creation,
automation GitHub Release creation/modification, TestPyPI upload, PyPI publication, solver
execution, or v1.0.0.

The rc9 release-draft approval review is tracked in
`docs/rc9_release_draft_approval_review.md`, and the future version-switch
preflight checklist is tracked in `docs/rc9_version_switch_preflight_checklist.md`.
The release draft approval is recorded separately and does not authorize
automation tag creation, GitHub release creation, TestPyPI upload, PyPI
publication, solver execution, or v1.0.0.
The approval status manifest is machine-checkable evidence for that same
release-draft, manual tag verification, and manual GitHub Release verification state
and is included in quality/readiness gates.

## Post-tag Verification Status

The `v0.9.0rc9` tag was manually created and verified by the maintainer:

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`

Codex / automation did not create or push the tag. The maintainer manually
created and verified the `v0.9.0rc9` GitHub Release as a prerelease. TestPyPI
upload, PyPI publication, optional solver execution, and v1.0.0 remain not
approved.

## GitHub Release Manual Approval Status

GitHub Release creation was approved for manual maintainer action only. The
maintainer manually created and verified the GitHub Release. Codex / automation
must not create or modify the GitHub Release.

- Approval record: `docs/rc9_github_release_creation_approval_2026-05-22.md`
- Manual operation packet: `docs/rc9_manual_github_release_creation_packet.md`
- Pre-release verification:
  `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- GitHub Release verification:
  `docs/rc9_github_release_verification_2026-05-22.md`
- Manual body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`
- Post-GitHub-release readiness run:
  `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`
- Post-GitHub-release readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`

The current GitHub Release body contains draft-only / release-not-created
wording inherited from the draft text; any correction is manual-only. TestPyPI
upload, PyPI publication, optional solver execution, and v1.0.0 remain not
approved.
