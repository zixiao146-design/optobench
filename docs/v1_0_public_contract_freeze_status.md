# v1.0 Public Contract Freeze Status

- Status: approved
- Approval type: maintainer-approved documentation freeze
- Approval date: 2026-05-16
- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- Freeze baseline commit: 6e7ddf9c1811685c12db16bffb55cd76455267fe
- TestPyPI uploaded and verified: yes
- PyPI published: no
- PyPI publication approval: not granted
- v1.0.0 released: no

## Frozen areas

- `optical-spec` console script
- Documented CLI commands
- Documented CLI options covered by tests
- Schema public fields
- Adapter registry names
- `adapter-list --json` top-level shape
- `workflow-plan --json` top-level shape
- Examples manifest
- Package metadata/versioning semantics
- No-default solver/LLM/proprietary guarantees

## Not frozen / not claimed

- Generated adapter internals
- Workflow internals
- Optional solver validation internals
- External LLM-assisted parsing internals
- Proprietary export-only targets
- Production-grade physical validation
- Formal convergence proof
- Elmer Level 3 validation

## Important

- This freeze does not publish PyPI.
- This freeze does not create `v1.0.0`.
- This freeze does not create any tag or GitHub release.
- PyPI publication remains separately gated.
- `v1.0.0` remains separately gated.
- v1.0.0 release criteria are documented in
  `docs/v1_0_release_criteria.md`.
- API/frontend Agent Studio planning is future/Phase 2 work and is not part of
  the approved frozen surface.

## rc9 API Surface Classification Addendum

- Post-freeze backend APIs are classified in
  `docs/api_surface_classification.md`.
- Preview APIs are not automatically part of the frozen v1.0 public contract.
- Maintainer evidence and governance APIs are maintainer-facing unless
  explicitly promoted.
- The frozen contract remains the narrower CLI/schema/adapter/workflow surface
  listed above.
- `api_contract_version: "0.1"` remains candidate / frontend-readiness, not a
  full v1.0 frozen API contract.
- API promotion and classification changes require
  `docs/api_change_governance.md`, `docs/api_contract_promotion_workflow.md`,
  and the classification change template.
- Fixture stability, PyPI publication, and backend evidence docs do not expand
  the frozen contract by themselves.

## Frozen Surface Compatibility Guard

- `docs/v1_0_frozen_surface_compatibility.md` records the machine-checked
  compatibility rule for the frozen surface.
- `examples/public_contract/` stores stable shape fixtures for the console
  script, CLI command names, schema public fields, adapter registry names,
  `adapter-list --json`, `workflow-plan --json`, and no-default execution
  guarantees.
- `scripts/check_v1_0_frozen_surface_compatibility.py` must pass before any
  future v1.0.0 release.
- Preview APIs remain non-frozen unless separately promoted through the API
  contract promotion workflow.
