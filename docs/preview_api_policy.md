# Preview API Policy

## Purpose

Preview APIs let rc9 backend evidence, diagnostics, calculators, and governance
work be exercised by local tools and fixtures without treating every endpoint as
frozen v1.0 public contract.

## Policy

- Preview APIs may change before v1.0 unless explicitly promoted.
- Preview APIs require docs, fixtures, and tests.
- Fixture coverage is regression evidence, not a public-contract freeze.
- Evidence and governance endpoints are maintainer-facing.
- Public users should rely first on the frozen CLI, schema, adapter registry,
  and workflow-plan surfaces.
- PyPI publication does not imply preview API freeze.
- Preview APIs do not imply production-grade physical validation, production-grade
  solver validation, formal convergence proof, or optical correctness.

## Promotion

Promotion from preview to candidate-stable or frozen requires an explicit
maintainer decision, manifest update, tests, migration notes if needed, and
release governance review.
Use `docs/api_contract_promotion_workflow.md` and
`docs/api_change_requests/api_surface_classification_change_template.md` for
promotion requests. API fixture stability alone is not sufficient.

## Safety

Preview endpoints must preserve no-default external solver execution, no-default
external LLM, no upload, no tag creation, and no release creation boundaries.

## Frozen Surface Compatibility

`docs/v1_0_frozen_surface_compatibility.md` and
`scripts/check_v1_0_frozen_surface_compatibility.py` guard the frozen
CLI/schema/adapter/workflow surface. Preview APIs remain non-frozen unless they
are explicitly promoted; PyPI publication does not imply preview API freeze.

## rc9 Promotion Review

The rc9 promotion review keeps preview APIs preview. The review is documented
in `docs/api_contract_promotion_review.md` and the endpoint decisions are in
`docs/candidate_api_decision_matrix.md`. Future promotion requires the
promotion workflow and a maintainer decision; it is not triggered by PyPI
publication or fixture stability alone.
