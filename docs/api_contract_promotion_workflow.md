# API Contract Promotion Workflow

Promotion is the explicit process for moving an API surface to a stronger
contract bucket. Promotion is never automatic.

## Promotion Levels

1. Preview -> candidate-stable.
2. Candidate-stable -> frozen.
3. Frozen -> breaking-change policy.

## Promotion to Candidate-stable

Required before a preview endpoint can become candidate-stable:

- Stable request/response fixture history.
- Complete docs.
- Stable safety flags.
- No known contract drift.
- Maintainer approval.
- Updated `docs/public_contract_manifest.json`.
- Passing `python scripts/check_api_surface_classification.py`.

## Promotion to Frozen

Required before a candidate-stable endpoint can enter the frozen v1.0 public
contract:

- Explicit maintainer approval.
- v1.0 public contract impact review.
- Migration risk review.
- Backwards compatibility review.
- `api_contract_version` decision.
- Release notes update.
- Updated docs, fixtures, manifest, and tests.

## Breaking Changes

Once a surface is frozen, removals, renames, incompatible request/response
changes, or semantic changes must follow `docs/v1_0_breaking_change_policy.md`.

## Boundaries

- API fixture stability alone is not sufficient for promotion.
- PyPI publication does not imply promotion.
- Promotion does not imply production-grade validation, formal convergence
  proof, or optical correctness.

## Frozen Surface Guard

Promotion into the frozen v1.0 surface also requires
`scripts/check_v1_0_frozen_surface_compatibility.py` to pass after the public
contract fixtures and manifest are updated. Preview APIs remain non-frozen
until that explicit promotion is approved.

## rc9 Promotion Review Inputs

Before a future promotion request, review:

- `docs/api_contract_promotion_review.md`.
- `docs/candidate_api_decision_matrix.md`.
- `docs/api_promotion_readiness_checklist.md`.
- `docs/api_change_requests/api_contract_promotion_decision_template.md`.

The current rc9 promotion review result is no new frozen promotions.
