# rc9 Go / No-go Matrix

This matrix records maintainer-facing next decisions for `0.9.0rc9`.
It does not approve tags, releases, TestPyPI upload, or PyPI publication.

| Decision | Current recommendation | Required approval | Blockers | Evidence status | Risk | Next action |
|---|---|---|---|---|---|---|
| Prepare v0.9.0rc9 release draft | Approved for draft preparation | Maintainer release-draft approval recorded | Tag/release/upload still separate | `docs/rc9_release_draft_approval_2026-05-22.md` and draft materials available | Mistaking draft approval for release | Prepare draft materials only; do not tag/release/upload |
| Publish TestPyPI | No | Explicit TestPyPI approval for selected version | Upload command not authorized | TestPyPI only 0.9.0rc6.dev0 verified | Confusing version channel | Keep no-upload preflight only |
| Publish PyPI | No | Explicit PyPI publication approval | PyPI decision not granted | PyPI checklist exists; package unpublished | Permanent public package claim | Keep PyPI deferred |
| Prepare v1.0.0 planning package | Review-ready | Maintainer release approval still required | v1.0.0 approval not granted | Planning package, blocker register, PyPI gate, release sequence, checklist, and review decision available | Mistaking planning for release approval | Continue backend readiness engineering |
| Create v1.0.0 release | No | Explicit v1.0.0 release approval | Final version, notes, verification missing | v1.0 readiness docs exist | Premature stable release | Do not create tag/release |
| Resume frontend polish | Optional future | Maintainer frontend-scope approval | Not a backend blocker | Local MVP and demo package exist | Distracting from backend readiness | Keep as future work |
| Continue backend hardening | Yes | Current maintainer direction is sufficient | None for docs/tests audit | Benchmarks, evidence, and gates exist | Low | Continue conservative backend work |
| Add backend evidence drift guards | Done | Current maintainer direction is sufficient | None | Invariant checker, fixture drift policy, and solver evidence immutability policy added | Low | Keep checker in smoke scripts |
| Run unified rc9/v1 readiness suite | Available | None for local evidence collection; maintainer approval for any decision that follows | Full run can be time-consuming | `scripts/run_rc9_v1_readiness_suite.sh`, evidence index, and go/no-go template available | Low | Use before future rc9/PyPI/v1.0 decision review |
| Record unified suite review decision | Done | No release approval implied | Release/upload/tag/version approvals still not granted | `docs/rc9_v1_readiness_suite_review_decision.md` and `docs/rc9_v1_go_no_go_current_status.md` available | Low | Continue backend readiness engineering |
| Record no-skip suite run evidence | Done | No release approval implied | Release/upload/tag/version approvals still not granted | `docs/rc9_v1_readiness_suite_run_2026-05-22.md` and `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json` available | Low | Use as evidence input only |
| Record approval-gated suite run evidence | Done | No release approval implied | Release/upload/tag/version approvals still not granted | `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md` and `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json` available | Low | Use as current 22-check evidence input only |
| Record version switch approval and verification | Done | Exact version-switch phrase recorded | Release/upload/tag approvals still not granted | `docs/rc9_version_switch_approval_2026-05-22.md` and `docs/rc9_version_switch_verification_2026-05-22.md` available | Low | Keep tag/release/upload blocked |
| Prepare rc9 draft packet materials | Draft materials available | Release draft preparation approved only | Release/upload/tag/further-version approvals still not granted | `docs/release_notes_v0.9.0rc9.md`, `docs/github_release_draft_v0.9.0rc9.md`, and `docs/rc9_release_draft_decision_packet.md` available | Low | Use for release draft preparation only |
| Review rc9 release-draft approval | Done for draft preparation | Exact release-draft approval phrase recorded | Tag/release/upload approval not granted | `docs/rc9_release_draft_approval_2026-05-22.md` and `docs/rc9_release_draft_approval_verification_2026-05-22.md` available | Medium | Do not tag/release/upload |
| Review rc9 tag creation approval | Approved for manual maintainer action only | Exact tag approval phrase recorded | Automation tag creation prohibited by `docs/versioning_policy.md` | `docs/rc9_tag_creation_approval_2026-05-22.md` and `docs/rc9_manual_tag_creation_packet.md` available | Medium | Maintainer may use manual packet; Codex must not create/push tag |
| Review rc9 GitHub Release creation approval | Manually created and verified by maintainer | Exact GitHub Release approval phrase recorded | Automation GitHub Release creation/modification prohibited by `docs/versioning_policy.md`; TestPyPI/PyPI still not approved | `docs/rc9_github_release_creation_approval_2026-05-22.md`, `docs/rc9_manual_github_release_creation_packet.md`, `docs/rc9_github_release_preflight_verification_2026-05-22.md`, and `docs/rc9_github_release_verification_2026-05-22.md` available | Medium | Keep release body correction manual-only; do not upload/publish |
| Correct GitHub Release body | Manual maintainer action packet only | Separate maintainer action if they choose to edit the body | Current body contains draft-only / release-not-created wording from the draft text | `docs/rc9_manual_github_release_body_correction_packet.md` available | Low | Maintainer may edit manually; Codex must not run `gh release edit` |
| Check rc9 release approval status manifest | Manual tag and GitHub Release verification gate available | No automation tag/release/upload approval implied | Upload approvals remain not granted / not approved; local/remote tag and GitHub Release must verify as maintainer-created evidence | `validation/rc9_release_approval_status.json`, `scripts/check_rc9_release_approval_status.py`, and `docs/rc9_release_approval_status_manifest.md` available | Low | Keep in quality/readiness gates |

## Boundary

- No production-grade physical validation is claimed.
- No production-grade solver validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- tag creation is approved for manual maintainer action only.
- manual tag approval.
- No automation tag creation is authorized.
- No automation GitHub Release creation or modification is authorized.
- Elmer remains deferred and not Level 3.

## v1.0 planning package

The planning package consists of `docs/v1_0_planning_package.md`,
`docs/v1_0_final_blocker_register.md`, `docs/v1_0_pypi_gate.md`,
`docs/rc9_to_v1_0_release_sequence.md`,
`docs/v1_0_maintainer_approval_checklist.md`, and
`docs/v1_0_planning_review_decision.md`. It does not approve `v1.0.0`, PyPI,
TestPyPI, tag creation, or GitHub release creation.

## Selected next track

`docs/rc9_next_track_decision.md` selects continued backend readiness
engineering. rc9 release draft preparation is approved, tag creation was
manually performed and verified, and GitHub Release creation was manually
performed and verified. TestPyPI, PyPI, `v1.0.0` release draft, automation
GitHub Release creation/modification, automation tag creation, and further
version change are not selected. The blocked automation path remains:
automation GitHub Release creation/modification, automation tag creation.

## Drift guard status

`scripts/check_backend_evidence_invariants.py` is part of rc9 backend hardening.
It checks release/PyPI state, optional solver evidence invariants, Elmer
deferral, preview boundary non-claims, application benchmark counts, and API
fixture manifest safety flags without running solvers or performing upload,
tag, or release actions.

## Contract Drift Note

API surface classification is now a required rc9 guard before any future rc9
release draft or v1.0 planning step. New `/api/*` endpoints must be classified
in `docs/public_contract_manifest.json`; preview endpoints are not automatically
frozen.

## Packaging / PyPI Metadata Gates

Any future TestPyPI, PyPI, rc9 release draft, or v1.0.0 decision must include:

- `python scripts/audit_packaging_metadata.py`
- `python scripts/audit_runtime_environment.py`
- `python -m build`
- `python scripts/audit_package_contents.py`
- `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`
- `docs/dependency_boundary_policy.md`
- `docs/pypi_metadata_readiness_audit.md`
- `docs/license_and_attribution_audit.md`
- `docs/runtime_compatibility_matrix.md`
- `docs/clean_install_matrix.md`

Current recommendation remains: PyPI no, TestPyPI no, tag/release no, and
continue backend hardening yes.

## CI/platform compatibility gates

Any future rc9 release draft, PyPI decision, or v1.0.0 planning step must also
include:

- `docs/ci_platform_compatibility_matrix.md`
- `docs/local_vs_ci_verification_coverage.md`
- `docs/ci_safety_policy.md`
- `python scripts/audit_ci_workflows.py`

Current recommendation: expand CI only by explicit decision. Automatic CI
claims remain Linux/Python 3.11, with macOS local evidence and Windows deferred
/ not currently covered.

## CI coverage decision package

The rc9 CI coverage decision package adds
`docs/ci_coverage_decision_matrix.md`,
`docs/python_version_support_policy.md`, `docs/platform_support_policy.md`,
`docs/ci_matrix_expansion_plan.md`, `validation/ci_coverage_status.json`, and
`python scripts/check_ci_coverage_status.py`.

Current recommendations: keep current Linux/Python 3.11 CI yes; broader Python
matrix candidate for future decision; macOS CI candidate / optional; Windows CI
deferred; clean install CI candidate only if it becomes a release blocker;
optional solver CI no; TestPyPI/PyPI workflows manual only and separately
approved.

## Unified rc9/v1 readiness suite

`scripts/run_rc9_v1_readiness_suite.sh` runs or references the rc9/v1 readiness
checks in a stable order and can write a JSON report with
`OSA_READINESS_SUITE_REPORT`. The supporting docs are
`docs/rc9_v1_readiness_suite.md`,
`docs/rc9_v1_readiness_evidence_index.md`, and
`docs/rc9_v1_go_no_go_review_template.md`. The current review decision and
status are recorded in `docs/rc9_v1_readiness_suite_review_decision.md` and
`docs/rc9_v1_go_no_go_current_status.md`.

The suite is evidence collection only. It records rc9 release draft preparation
approval when present, but does not authorize TestPyPI upload, PyPI
publication, tag/release creation, further version change, solver execution, or
`v1.0.0`.
The 2026-05-22 no-skip readiness suite run is available as evidence. A passing
run is necessary review input, not sufficient release approval.

The approval-gated 2026-05-22 readiness suite run is available as current
22-check evidence. The historical archived 2026-05-22 run remains 21-check
evidence. This run does not authorize version switch, tag creation, GitHub
release creation, TestPyPI upload, PyPI publication, solver execution, or
v1.0.0.
The historical archived 2026-05-22 run remains 21-check evidence.

The v0.9.0rc9 release notes draft, GitHub release draft text, and release draft
decision packet are available under the approved release draft preparation
scope only. These draft materials do not authorize further version change, tag
creation, GitHub release creation, TestPyPI upload, PyPI publication, solver
execution, or v1.0.0.
Draft materials do not authorize further version change.

The rc9 release-draft approval review records approved release draft
preparation, and the version-switch preflight checklist records the completed
approved version switch trail.
Review records are `docs/rc9_release_draft_approval_review.md`,
`docs/rc9_release_draft_approval_2026-05-22.md`, and
`docs/rc9_release_draft_approval_verification_2026-05-22.md`.
The version switch checklist is `docs/rc9_version_switch_preflight_checklist.md`.
The machine-checkable rc9 release approval status gate records the approved
version switch, approved rc9 release draft preparation, manual tag
verification, and manual GitHub Release verification. No automation tag
creation, automation GitHub Release creation/modification, TestPyPI upload,
PyPI publication, solver execution, or v1.0.0 release is authorized.

## Post-tag Current Status

- The `v0.9.0rc9` tag was manually created and verified by the maintainer.
- Codex / automation did not create or push the tag.
- Verification record: `docs/rc9_tag_creation_verification_2026-05-22.md`.
- Post-tag readiness evidence:
  `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md` and
  `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`.
- GitHub Release creation was approved for manual maintainer action only.
- The `v0.9.0rc9` GitHub Release was manually created and verified by the
  maintainer as a prerelease.
- Codex / automation did not create or modify the GitHub Release.
- Manual GitHub Release body correction packet:
  `docs/rc9_manual_github_release_body_correction_packet.md`.
- Post-GitHub-release readiness run:
  `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`.
- Post-GitHub-release readiness JSON:
  `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`.
- TestPyPI upload, PyPI publication, optional solver execution, and v1.0.0
  remain not approved.
