# API Surface Classification

This document classifies the rc9 CLI, API, schema, example, and evidence
surfaces so the earlier v1.0 public-contract freeze is not accidentally
expanded by post-freeze backend work.

## Frozen / v1.0 Public Contract

The frozen surface remains narrow and explicit:

- `optical-spec` console script.
- Documented CLI commands covered by contract tests.
- Core schema public fields.
- Adapter registry names: `meep`, `mpb`, `gmsh`, `elmer`, `optiland`.
- `adapter-list --json` top-level shape.
- `workflow-plan --json` top-level shape.
- No-default solver, no-default external LLM, and no-default proprietary solver guarantees.

Post-freeze `/api/*` additions are not automatically frozen into the v1.0
public contract.

## Candidate-stable

Candidate-stable surfaces are documented and fixture-covered, but remain
governed by `api_contract_version: "0.1"` and are not full v1.0 frozen API
unless explicitly promoted.

- Local Agent API base contract version `0.1`.
- Core local API endpoints such as `/api/health`, `/api/version`,
  `/api/adapters`, `/api/schema`, `/api/parse`, `/api/validate`,
  `/api/workflow-plan`, `/api/adapter-preview`, `/api/examples`,
  `/api/agent-trace`, and `/api/agent-session`.
- Backend evidence summary may be used as maintainer-facing stable-enough
  evidence, but it remains governance evidence rather than a user-facing
  v1.0 frozen API.

## Preview / rc9 Evolving

Preview endpoints require docs, fixtures, and tests, but may change before
v1.0 unless explicitly promoted:

- Application-domain benchmark endpoints.
- application-domain benchmark endpoints remain preview unless promoted.
- Optical calculator endpoints.
- Source, monitor, and observable diagnostics endpoints.
- Adapter-native mapping and golden-coverage endpoints.
- Material diagnostics endpoints.
- Optional solver readiness and evidence endpoints.
- optional solver readiness and evidence endpoints remain preview/governance
  until explicitly promoted.
- Backend validation maturity endpoint.

Preview API stability is fixture-backed, not equivalent to v1.0 public-contract freeze.

## Maintainer-evidence / Governance Surface

These surfaces exist primarily for release governance and maintainer review:

- Backend capability report.
- Backend evidence summary.
- Backend evidence invariants.
- Optional solver evidence records.
- Validation maturity matrix.
- API surface classification checks.

Governance surfaces are allowed to evolve as the readiness process evolves.

## Explicitly Not Public Contract

The following are not public contract:

- Generated adapter internals.
- Raw solver artifacts.
- Optional solver execution outputs.
- Frontend layout.
- Internal agent trace implementation details.
- Proprietary or future integrations.

## Guard

Run:

```bash
python scripts/check_api_surface_classification.py
```

The checker loads `docs/public_contract_manifest.json`, introspects the local
FastAPI app, and fails if any `/api/*` endpoint is unclassified.
It also verifies governance metadata and prints
`API CHANGE GOVERNANCE CHECKS PASSED` and
`API CONTRACT PROMOTION REVIEW PASSED`.

No solver execution, upload, tag creation, or release creation is performed.

## Change Governance

API classification changes follow `docs/api_change_governance.md`. New
endpoints must use `docs/api_endpoint_addition_checklist.md`, promotion must
follow `docs/api_contract_promotion_workflow.md`, deprecation must follow
`docs/api_deprecation_policy.md`, and classification changes should use
`docs/api_change_requests/api_surface_classification_change_template.md`.
Promotion is never automatic.

## Frozen Compatibility Guard

`docs/v1_0_frozen_surface_compatibility.md` and
`scripts/check_v1_0_frozen_surface_compatibility.py` guard the frozen
CLI/schema/adapter/workflow surface with fixtures under
`examples/public_contract/`. Preview APIs and maintainer-governance endpoints
remain outside the frozen surface unless the promotion workflow explicitly
moves them.

## rc9 Promotion Review

The rc9 promotion review is recorded in
`docs/api_contract_promotion_review.md` and
`docs/candidate_api_decision_matrix.md`.

- Promotion review completed: yes.
- Promotion review result: no new frozen promotions.
- Candidate-stable APIs remain candidate-stable.
- Preview APIs remain preview.
- Maintainer-governance endpoints remain maintainer-facing.
- Future promotion requires an explicit decision record and maintainer approval.
