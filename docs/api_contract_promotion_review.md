# API Contract Promotion Review

## Current State

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- v1.0 public contract freeze: approved
- Frozen surface compatibility guard: available
- API surface classification: available
- PyPI: not published
- v1.0.0: not released

## Review Principle

- No automatic promotion.
- Fixture stability alone is not enough.
- PyPI publication does not imply promotion.
- Preview/governance endpoints remain non-frozen unless explicitly approved.
- Candidate-stable endpoints require stability, docs, fixture, compatibility, and maintainer review before promotion.

## Buckets Reviewed

- Frozen: CLI, schema, adapter registry, workflow JSON shape, and no-default execution guarantees.
- Candidate-stable: Local Agent API core endpoints with `api_contract_version` 0.1.
- Preview: rc9 evolving diagnostics, calculator, material, application-domain, and validation endpoints.
- Maintainer-governance: backend capability/evidence and release-governance endpoints.
- Non-contract: generated internals, raw solver artifacts, frontend layout, and future/proprietary integrations.

## Current Decision

- Keep existing frozen surface unchanged.
- Keep candidate-stable APIs candidate-stable.
- Keep preview APIs preview.
- Keep governance/evidence APIs maintainer-facing.
- No endpoint promoted to frozen in this review.

## Promotion Candidates For Future Review

The following are future consideration only, not promoted now, and require maintainer approval:

- Local Agent API core health/version/schema endpoints may be considered for candidate-to-frozen review after final v1.0 API impact review.
- `/api/adapters`, `/api/parse`, `/api/validate`, and `/api/workflow-plan` may be considered because they mirror frozen CLI/schema/workflow surfaces, but they remain candidate-stable now.
- `/api/backend-evidence-summary` may remain stable enough for maintainer workflows, but it is governance evidence and is not promoted now.
- Application-domain benchmark summary endpoints may be considered after longer fixture history, but they remain preview now.

## Explicit Non-promotions

The following are explicitly not promoted to frozen in this review:

- Backend evidence/governance endpoints.
- Optional solver readiness/evidence endpoints.
- Application domain benchmark endpoints.
- Raw adapter preview internals.
- Generated solver artifact details.
- Frontend layout.

## Safety Boundaries

- No tag creation is authorized.
- No GitHub release is authorized.
- No TestPyPI upload is authorized.
- No PyPI publication is authorized.
- No production-grade validation claim is authorized.
- No formal convergence proof claim is authorized.
- No optical correctness claim is authorized.
