# rc9 Release Approval Status Manifest

`validation/rc9_release_approval_status.json` is the machine-checkable approval gate
for the current rc9 release-draft state. The machine-checkable approval gate
records that the version switch is approved and performed, and that rc9
release draft preparation is approved. Tag creation, GitHub release creation,
TestPyPI upload, PyPI publication, v1.0.0, and optional solver execution remain
not granted or not approved.

The checker, `scripts/check_rc9_release_approval_status.py`, verifies:

- version is `0.9.0rc9` in `pyproject.toml` and `__version__`;
- only `version_switch_to_0_9_0rc9` and `rc9_release_draft` are approved;
- all tag/release/upload/PyPI/v1.0.0/optional-solver approvals remain not
  granted or not approved;
- evidence files exist;
- no `v0.9.0rc9` tag exists locally;
- no release/upload/tag approval is recorded.

Run:

```bash
python3.11 scripts/check_rc9_release_approval_status.py --json
```

The approval-gated 2026-05-22 readiness suite run is available as current
22-check evidence:

- `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`

The historical archived 2026-05-22 run remains 21-check evidence and is not
modified by the approval-gated record.
The approval-gated 2026-05-22 readiness suite run is available as current 22-check evidence.
The historical archived 2026-05-22 run remains 21-check evidence.

Post-version-switch and release-draft approval evidence:

- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_version_switch_approval_2026-05-22.md`
- `docs/rc9_version_switch_verification_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`

This manifest records approved rc9 release draft preparation.
This manifest records the approved and performed version switch.
This manifest does not approve tag creation.
This manifest does not approve GitHub release creation.
This manifest does not approve TestPyPI upload.
This manifest does not approve PyPI publication.
This manifest does not approve v1.0.0.
This manifest does not approve optional solver execution.

Future maintainers should treat this manifest as the current release-draft
approval state; future maintainers should not treat it as tag, GitHub release,
upload, or publication approval. If a maintainer later provides an explicit approval phrase
for another gate, add a separate approval record first, then update this
manifest as part of that approved task. Do not directly flip any remaining gate
into an approved state without the matching review record.
future maintainer approval remains required for tag creation, GitHub release
creation, TestPyPI upload, PyPI publication, v1.0.0, and optional solver
execution.
