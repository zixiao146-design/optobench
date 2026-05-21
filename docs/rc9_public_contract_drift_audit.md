# rc9 Public Contract Drift Audit

## Current State

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- v1.0 public contract freeze: approved
- PyPI: not published
- v1.0.0: not released

## What Changed After Freeze

The original frozen surface was CLI/schema/adapter/workflow oriented. After the
freeze, rc7/rc8/rc9 backend readiness added or expanded:

- Backend evidence APIs.
- Application domain APIs.
- Validation maturity APIs.
- Optional solver governance docs and evidence records.
- Optical calculators and diagnostics APIs.
- Material provenance and material diagnostics APIs.
- Source, monitor, observable, and adapter-native mapping APIs.

## Drift Risk

- Users may confuse preview endpoints with the frozen v1.0 surface.
- Backend evidence APIs may evolve as maintainer review needs evolve.
- Fixture stability does not equal v1.0 public contract.
- Frontend demo availability does not freeze layout or interaction details.
- PyPI publication, if approved later, should not imply preview API freeze.

## Decision

- Do not expand the frozen v1.0 contract automatically.
- Classify new surfaces as preview, candidate, or governance unless explicitly
  approved for promotion.
- Keep `api_contract_version` unchanged unless a deliberate API contract update
  is approved.
- Preserve existing frozen CLI/schema/adapter/workflow surfaces.
- Keep no production-grade physical validation claim, no production-grade solver
  validation claim, no formal convergence proof claim, and no optical
  correctness claim in scope.

## Next Action

- Maintain API surface classification docs.
- Add and run tests to ensure new endpoints are classified.
- Use `docs/api_change_governance.md` for additions, removals, model changes,
  deprecations, renames, and classification changes.
- Use `docs/api_contract_promotion_workflow.md` before any preview or
  candidate-stable surface is promoted.
- Keep PyPI and v1.0 decisions separately gated.
- Continue rc9.dev0 backend readiness engineering without tag, release, upload,
  or version changes.

## Compatibility Guard Added

The rc9 frozen surface guard records the intended frozen CLI/schema/adapter and
workflow JSON shapes in `examples/public_contract/` and checks them with
`scripts/check_v1_0_frozen_surface_compatibility.py`. The guard also confirms
that preview APIs and maintainer-governance endpoints are not listed as frozen.

## Promotion Review Result

`docs/api_contract_promotion_review.md` and
`docs/candidate_api_decision_matrix.md` complete the rc9 promotion review.
The result is no new frozen promotions: candidate-stable APIs remain
candidate-stable, preview APIs remain preview, and governance/evidence APIs
remain maintainer-facing. Future promotion requires an explicit promotion
decision record and maintainer approval.
