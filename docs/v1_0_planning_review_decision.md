# v1.0 Planning Review Decision

This decision records the maintainer review outcome for the v1.0 planning
package. It does not approve a version change, release draft, tag, GitHub
release, TestPyPI upload, or PyPI publication. Tag creation approval for
`v0.9.0rc9` is recorded for manual maintainer action only and does not affect
`v1.0.0`.

## Current state

- Current public prerelease: v0.9.0rc8
- Current package version: 0.9.0rc9
- Version switch from 0.9.0rc9.dev0 to 0.9.0rc9: approved and performed
- v0.9.0rc9 tag creation approval: granted for manual maintainer action only
- automation tag creation: prohibited by project policy
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: manually created and verified by maintainer
- v1.0.0 tag: not created
- v1.0 public contract freeze: approved

## Reviewed artifacts

- `docs/v1_0_planning_package.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/v1_0_pypi_gate.md`
- `docs/rc9_to_v1_0_release_sequence.md`
- `docs/v1_0_maintainer_approval_checklist.md`
- `docs/rc9_v1_0_readiness_gap_audit.md`
- `docs/rc9_go_no_go_matrix.md`
- `docs/rc9_release_strategy.md`

## Review conclusion

- v1.0 planning package status: review-ready
- v1.0.0 release approval: not granted
- PyPI publication approval: not granted
- TestPyPI upload approval: not granted
- v0.9.0rc9 release draft preparation: approved and recorded
- current next track: continue rc9 readiness/backend engineering; manual rc9
  tag approval is recorded, while automation tag creation, GitHub release, and
  v1.0.0 remain not approved

## Decision rationale

- Backend evidence is strong and reviewable.
- Application benchmarks pass 19 / 0 / 0.
- Optional solver evidence is closed for Gmsh / Optiland / Meep / MPB.
- Elmer remains deferred and is not Level 3.
- PyPI publication requires a separate explicit decision.
- v1.0.0 requires final release approval and a version switch.
- Preview/design-assist boundaries remain active.
- Backend evidence invariants now guard release/PyPI state, optional solver
  evidence status, API fixture drift, and preview boundary non-claims during
  continued rc9 backend readiness engineering.

## Explicit non-approvals

- no automation tag creation
- no GitHub release
- no TestPyPI upload
- no PyPI publication
- no v1.0.0
- No production-grade validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Recommended next step

- Continue rc9 v1.0 readiness/backend engineering.
- Revisit PyPI decision separately.
- Prepare v1.0.0 only after explicit maintainer approval.

## Follow-up Guardrail

The selected rc9 backend readiness track now includes the v1.0 frozen surface
compatibility guard. `scripts/check_v1_0_frozen_surface_compatibility.py` checks
the console script, documented CLI commands, schema public fields, adapter
registry names, `adapter-list --json`, `workflow-plan --json`, package version
semantics, and no-default solver/LLM/proprietary guarantees. Preview APIs remain
non-frozen unless explicitly promoted.
- Keep `scripts/check_backend_evidence_invariants.py` in the backend smoke path
  so future evidence drift is caught before release planning.

## rc9 Public Contract Drift Decision

- Public-contract drift audit is required before expanding the frozen surface.
- `docs/api_surface_classification.md` and
  `docs/rc9_public_contract_drift_audit.md` record that post-freeze APIs are
  candidate-stable, preview, or maintainer-governance unless explicitly promoted.
- `docs/api_change_governance.md`,
  `docs/api_endpoint_addition_checklist.md`, and
  `docs/api_contract_promotion_workflow.md` define how future additions and
  promotions are reviewed.
- `v1.0.0` remains not approved, and PyPI remains deferred.

## Contract Promotion Review Decision

- `docs/api_contract_promotion_review.md` records the rc9 promotion review.
- `docs/candidate_api_decision_matrix.md` records endpoint-by-endpoint decisions.
- The review result is no new frozen promotions.
- Candidate-stable APIs remain candidate-stable.
- Preview APIs remain preview.
- Maintainer-governance endpoints remain maintainer-facing.
- Future promotion requires explicit maintainer approval and a promotion
  decision record.

## Unified readiness review input

Future maintainer reviews should use the unified rc9/v1 readiness suite as an
input:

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
- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_decision_packet.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`

The suite can support rc9 release draft, PyPI, TestPyPI, or v1.0 discussions.
rc9 release draft preparation is approved and recorded, tag creation was
manually created and verified, and GitHub Release creation was manually
created and verified by the maintainer. Automation tag creation, automation
GitHub Release creation/modification, TestPyPI upload, PyPI publication, solver
execution, and `v1.0.0` remain not approved.

The recorded suite review decision accepts the suite as preflight evidence
input only. A passing suite is necessary review input, not sufficient release approval.
The 2026-05-22 no-skip readiness suite run is available as evidence and does
not authorize release, upload, tag/release creation, solver execution,
publication, or version change.
The approval-gated 2026-05-22 readiness suite run is available as current
22-check evidence. The historical archived 2026-05-22 run remains 21-check
evidence. This run does not authorize automation tag creation, automation GitHub Release creation/modification,
TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
The approved version switch from 0.9.0rc9.dev0 to 0.9.0rc9 is complete, and
the post-version-switch readiness suite run is available as 22-check evidence:
`docs/rc9_version_switch_verification_2026-05-22.md` and
`validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`.
This does not authorize automation tag creation, automation GitHub Release creation/modification, TestPyPI upload,
PyPI publication, solver execution, or v1.0.0.
The v0.9.0rc9 release notes draft, GitHub release draft text, decision packet,
and release-draft approval record are available for the approved release draft
preparation scope; they do not authorize automation tag creation, automation GitHub Release creation/modification,
TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
Draft materials do not authorize automation tag creation, automation GitHub Release creation/modification,
TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
The rc9 release-draft approval review now records release draft preparation
approval in `docs/rc9_release_draft_approval_review.md`. The version-switch
release draft preparation approval is recorded for rc9 only.
preflight checklist in `docs/rc9_version_switch_preflight_checklist.md` is
prepared for a completed approved task. No automation tag creation, automation
GitHub Release creation/modification, TestPyPI upload, PyPI publication, solver execution,
or v1.0.0 release is authorized.

## rc9 Post-tag Evidence

The `v0.9.0rc9` tag was manually created and verified by the maintainer. Codex /
automation did not create or push the tag. GitHub Release creation approval was
recorded for manual maintainer action only, and the maintainer manually created
and verified the `v0.9.0rc9` GitHub Release as a prerelease. Codex /
automation did not create or modify the release.

- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`

TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0
remain not approved.
