# API Change Governance

## Purpose

API change governance prevents public contract drift during rc9 development. It
keeps preview endpoints from being mistaken for the frozen v1.0 public contract
and keeps the v1.0 surface narrow, explicit, and reviewable.
The goal is to prevent public contract drift before it reaches release
readiness.

This policy applies to every future `/api/*` addition, removal, model change,
classification change, promotion, deprecation, or rename.

## Change Types

- Add endpoint.
- Remove endpoint.
- Change request model.
- Change response model.
- Change classification bucket.
- Promote preview to candidate-stable.
- Promote candidate-stable to frozen.
- Deprecate endpoint.
- Rename endpoint.

## Required Review Before Adding Any `/api/*` Endpoint

Every new endpoint must have a short review record before merge:

- Endpoint path.
- HTTP method.
- Purpose.
- Classification bucket.
- API fixture decision.
- Docs link.
- Safety flags.
- Release/PyPI implication.
- Whether it affects the v1.0 frozen contract.
- Maintainer approval if it promotes a surface to candidate-stable or frozen.

The default classification for new post-freeze endpoints is preview or
maintainer-governance unless a separate maintainer decision says otherwise.

## Required Tests

- OpenAPI test.
- Fixture test, or an explicit no-fixture reason.
- `python scripts/check_api_surface_classification.py`.
- Docs index coverage.
- Release engineering checks when the endpoint carries release, publication,
  solver, evidence, or other stateful semantics.

## Non-goals

- No automatic promotion to frozen.
- No PyPI implication.
- No production-grade validation implication.
- No formal convergence proof implication.
- No optical correctness implication.
- No default external solver, external LLM, upload, tag, or release behavior.

## Frozen Surface Compatibility

Changes to the frozen CLI/schema/adapter/workflow surface must update
`examples/public_contract/` and pass
`scripts/check_v1_0_frozen_surface_compatibility.py`. Preview API additions or
governance endpoint changes should stay out of the frozen fixtures unless a
maintainer approves promotion.

## rc9 Promotion Review

The current promotion review is recorded in
`docs/api_contract_promotion_review.md`; the endpoint-by-endpoint decision
matrix is `docs/candidate_api_decision_matrix.md`; promotion readiness is
tracked by `docs/api_promotion_readiness_checklist.md`; and future promotion
decisions should use
`docs/api_change_requests/api_contract_promotion_decision_template.md`.
The rc9 review records no new frozen promotions.
