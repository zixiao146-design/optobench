# rc9 Version Switch Approval - 2026-05-22

This is a maintainer approval record for the version switch only.

## Approval Phrase

I approve switching optical-spec-agent from 0.9.0rc9.dev0 to 0.9.0rc9.

## Approval Scope

- version switch approval: granted
- approved source version: 0.9.0rc9.dev0
- approved target version: 0.9.0rc9
- pyproject.toml version switch: approved
- __version__ switch: approved

## Still Not Approved

- rc9 release draft approval: not granted
- v0.9.0rc9 tag creation: not approved
- GitHub release creation: not approved
- TestPyPI upload: not approved
- PyPI publication: not approved
- v1.0.0 release approval: not granted
- optional solver execution: not approved

This approval record does not create a tag.
This approval record does not create a GitHub release.
This approval record does not authorize TestPyPI upload.
This approval record does not authorize PyPI publication.
This approval record does not authorize optional solver execution.
This approval record does not authorize v1.0.0.

## Reviewed Evidence

- `docs/rc9_release_draft_approval_review.md`
- `docs/rc9_version_switch_preflight_checklist.md`
- `validation/rc9_release_approval_status.json`
- `docs/rc9_release_approval_status_manifest.md`
- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_decision_packet.md`

## Required Follow-up

- update pyproject.toml to 0.9.0rc9
- update __version__ to 0.9.0rc9
- rerun pytest
- rerun build and package audits
- rerun make check
- rerun approval checker
- rerun approval-gated readiness suite
- record post-switch verification evidence

## Boundary

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
