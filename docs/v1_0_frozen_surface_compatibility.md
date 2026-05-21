# v1.0 Frozen Surface Compatibility

This document defines the machine-checked compatibility guard for the narrow v1.0 frozen public surface. It does not promote rc9 preview APIs or maintainer-governance endpoints into the frozen contract.

## Frozen Surface

- optical-spec console script
- documented CLI commands
- core schema public fields
- adapter registry names
- adapter-list --json response shape
- workflow-plan --json top-level response shape
- package version semantics
- no-default solver execution
- no-default external LLM
- no-default proprietary solver requirement

## Not Frozen

- preview API endpoints
- maintainer-governance endpoints
- generated adapter internals
- raw solver artifacts
- frontend layout
- optional solver execution output details

## Compatibility Rule

- Frozen surface changes require maintainer approval.
- Preview APIs do not auto-promote.
- PyPI publication does not freeze preview APIs.
- v1.0.0 release must pass compatibility guards.

## Guard

Run:

```bash
python scripts/check_v1_0_frozen_surface_compatibility.py
```

The guard checks the public-contract fixtures under `examples/public_contract/`, the current public contract manifest, and the local CLI/schema/adapter/workflow shapes. It performs no solver execution, no external LLM call, no upload, and no tag or release action.

## Promotion Review

The rc9 promotion review is documented in
`docs/api_contract_promotion_review.md` and
`docs/candidate_api_decision_matrix.md`. It records no new frozen promotions.
Preview APIs and maintainer-governance endpoints remain non-frozen unless a
future promotion decision explicitly updates the manifest, fixtures, docs, and
compatibility guard.
