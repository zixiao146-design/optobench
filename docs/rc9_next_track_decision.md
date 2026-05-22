# rc9 Next-track Decision

This decision selects the next rc9 track after review of the v1.0 planning
package. It does not authorize a release draft, version change, tag, GitHub
release, TestPyPI upload, or PyPI publication.

## Options considered

1. Prepare v0.9.0rc9 release draft
2. Publish TestPyPI
3. Publish PyPI
4. Prepare v1.0.0 release draft
5. Continue backend readiness engineering
6. Resume frontend polish
7. Prepare v1.0.0 planning package

## Decision

- selected: continue backend readiness engineering
- not selected: rc9 release draft
- not selected: TestPyPI
- not selected: PyPI
- not selected: v1.0.0 release draft
- not selected: tag/release
- not selected: version change

## Rationale

- rc9.dev0 just started.
- v1.0 planning package is review-ready but not release-approved.
- PyPI is still deferred.
- Backend evidence is strong, but release sequencing remains separate.
- Frontend polish is optional future work, not a current blocker.

## Boundary

- Current public prerelease remains v0.9.0rc8.
- Current package version is 0.9.0rc9 after the approved version switch.
- v0.9.0rc9 tag has not been created.
- v1.0.0 tag has not been created.
- No TestPyPI upload is approved.
- No PyPI publication is approved.
- No production-grade validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.

## Public-contract Drift Guard

- `docs/api_surface_classification.md` and
  `docs/rc9_public_contract_drift_audit.md` must remain current.
- `/api/*` endpoints added during rc9 must be classified before they count as
  release-ready backend evidence.
- Preview APIs are not selected for automatic promotion into the frozen v1.0
  contract.
- Any future endpoint addition or promotion must follow
  `docs/api_change_governance.md` and
  `docs/api_contract_promotion_workflow.md`.

## Frozen Surface Guard

The selected backend readiness track includes
`scripts/check_v1_0_frozen_surface_compatibility.py` and fixtures in
`examples/public_contract/`. This guard protects the frozen
CLI/schema/adapter/workflow surface while keeping preview APIs and
maintainer-governance endpoints outside the frozen contract unless promoted.

## Promotion Review Track

The selected backend readiness track now includes the contract promotion review
package:

- `docs/api_contract_promotion_review.md`
- `docs/candidate_api_decision_matrix.md`
- `docs/api_promotion_readiness_checklist.md`
- `docs/api_change_requests/api_contract_promotion_decision_template.md`

No endpoint is promoted to frozen in this track. Candidate-stable and preview
surfaces remain classified, and future promotion requires an explicit decision.
