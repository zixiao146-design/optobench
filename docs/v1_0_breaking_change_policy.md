# v1.0 Breaking Change Policy

## Before v1.0

- Breaking changes may still occur.
- Breaking changes must be documented in migration notes.
- The public contract manifest should be updated when public CLI, schema,
  adapter, workflow, example, or package metadata boundaries change.

## After v1.0 freeze

- Changes to the frozen public surface require maintainer approval.
- Breaking changes require explicit migration notes.
- Generated internals may change unless documented as frozen.
- Preview/scaffold outputs may change.
- PyPI publication still requires separate approval.
- Final `v1.0.0` release still requires separate approval.

## Versioning expectations

- Release candidates use `rcN`.
- Post-release main uses `rcN+1.dev0`.
- Final `v1.0.0` requires separate approval.

This policy records that the public contract freeze is approved, but it does
not authorize PyPI publication, tag creation, GitHub release creation,
`v1.0.0` release, production-grade physical validation claims, or formal
convergence proof claims.

## rc9 API Classification

- Frozen changes are governed by the existing v1.0 breaking-change policy.
- Candidate-stable and preview `/api/*` endpoints are classified in
  `docs/api_surface_classification.md`.
- Preview API changes still require docs, fixtures, and tests, but they are not
  automatically v1.0 breaking changes unless the surface has been promoted.
- `api_contract_version` must not be changed without an explicit contract
  update decision.
- Deprecations follow `docs/api_deprecation_policy.md`.
- Frozen endpoint removals, renames, incompatible request/response changes, or
  semantic changes require this breaking-change policy and explicit maintainer
  approval.

## Frozen Surface Compatibility

The frozen surface compatibility guard in
`scripts/check_v1_0_frozen_surface_compatibility.py` is the machine check for
the current CLI/schema/adapter/workflow contract. Frozen surface changes require
maintainer approval; preview APIs do not auto-promote, and PyPI publication does
not freeze preview APIs.
