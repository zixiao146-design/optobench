# rc9 Release Approval Status Manifest

`validation/rc9_release_approval_status.json` is the machine-checkable
approval gate for the current rc9 release-draft state. The machine-checkable approval gate records that the
review remains pending, that all release/upload/tag/version actions remain not
granted or not approved, and that the current development version remains
`0.9.0rc9.dev0`.

The checker, `scripts/check_rc9_release_approval_status.py`, verifies:

- version remains `0.9.0rc9.dev0` in `pyproject.toml` and `__version__`;
- approvals are pending / not granted / not approved;
- evidence files exist;
- no `v0.9.0rc9` tag exists locally;
- no release/upload/version-switch approval is recorded.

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

This manifest does not approve rc9 release draft preparation.
This manifest does not approve version switch.
This manifest does not approve tag creation.
This manifest does not approve GitHub release creation.
This manifest does not approve TestPyPI upload.
This manifest does not approve PyPI publication.
This manifest does not approve v1.0.0.
This manifest does not approve optional solver execution.

Future maintainers should treat this manifest as the current pending state; future maintainers should not treat it as approval. If
a maintainer later provides an explicit approval phrase, add a separate
approval record first, then update this manifest as part of that approved task.
Do not directly flip this manifest into an approved state without the matching
review record.
