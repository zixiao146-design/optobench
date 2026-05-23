# rc9 Release Approval Status Manifest

`validation/rc9_release_approval_status.json` is the machine-checkable approval
gate for the current rc9 release state. This machine-checkable approval gate
now records that the version switch is approved and performed, rc9 release
draft preparation is approved, the `v0.9.0rc9` tag was manually created and
verified by the maintainer, and GitHub Release creation is approved for manual
maintainer action only. Codex / automation did not create, move, delete,
recreate, or push the tag, and Codex / automation must not create or modify the
GitHub Release.

TestPyPI upload, PyPI publication, v1.0.0, optional solver execution, and any
further version change remain not granted or not approved. Current GitHub
Release/prerelease status remains `v0.9.0rc8` until a maintainer manually
creates the `v0.9.0rc9` GitHub Release.

The checker, `scripts/check_rc9_release_approval_status.py`, verifies:

- package version is `0.9.0rc9` in `pyproject.toml` and `__version__`;
- schema version is `rc9_release_approval_status.v6`;
- `version_switch_to_0_9_0rc9` and `rc9_release_draft` are approved;
- `tag_creation_v0_9_0rc9` is `manually_created_and_verified`;
- `github_release_v0_9_0rc9` is `approved_pending_manual_creation`;
- tag approval, tag verification, and manual tag packet evidence files exist;
- GitHub Release approval and manual operation packet evidence files exist;
- `docs/versioning_policy.md` still says automation must not create release tags
  or GitHub releases;
- local `v0.9.0rc9` tag exists and resolves to a commit;
- remote `v0.9.0rc9` tag can be required with `--require-remote-tag`;
- GitHub Release absence can be required with `--require-github-release-absent`;
- TestPyPI upload/PyPI/v1.0.0/optional-solver approvals remain not granted or
  not approved;
- no upload/publication approval is recorded.

release draft preparation is approved.

Run:

```bash
python3.11 scripts/check_rc9_release_approval_status.py --json
python3.11 scripts/check_rc9_release_approval_status.py --json --require-remote-tag
python3.11 scripts/check_rc9_release_approval_status.py --json --require-remote-tag --require-github-release-absent
```

## Evidence Records

- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_tag_creation_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_tag_creation_preflight_verification_2026-05-22.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`

The historical archived readiness reports remain unchanged:
historical archived 2026-05-22 run remains 21-check evidence.

- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json` remains
  21-check evidence.
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
  remains approval-gated 22-check evidence before version switch.
- `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
  remains post-version-switch 22-check evidence.
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`
  remains release-draft approval 22-check evidence.
- `validation/readiness/rc9_v1_readiness_suite_tag_creation_approval_2026-05-22.json`
  remains manual tag-approval preflight 22-check evidence.

## Boundaries

This manifest records approved rc9 release draft preparation.
This manifest records the approved and performed version switch.
This manifest records that the `v0.9.0rc9` tag was manually created and verified
by the maintainer.
This manifest records GitHub Release creation approval for manual maintainer
action only.
This manifest does not approve automation tag creation.
This manifest does not approve automation GitHub Release creation.
This manifest does not record a created GitHub Release.
This manifest does not approve TestPyPI upload.
This manifest does not approve PyPI publication.
This manifest does not approve v1.0.0.
This manifest does not approve optional solver execution.

Future maintainers should treat this manifest as the current tag-verified and
GitHub-Release-approved-for-manual-creation rc9 state; they should not treat it
as upload, publication, or automation release approval. If a maintainer later
provides an explicit approval phrase for another gate, add a separate approval
record first, then update this manifest as part of that approved task. Do not
directly flip any remaining gate into an approved state without the matching
review record.
future maintainer approval remains required for TestPyPI upload, PyPI
publication, v1.0.0, and optional solver execution.
An explicit approval phrase is required before any remaining gate can change.
