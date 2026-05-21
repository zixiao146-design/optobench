# Local Agent API Versioning Policy

## Current status

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- Local Agent API status: frontend-readiness / candidate API
- Frontend implementation: local MVP implemented under `frontend/`
- PyPI: not published

## API contract version

- `api_contract_version`: "0.1"
- `package_version`: "0.9.0rc9.dev0"

The package version tracks Python package releases. The
`api_contract_version` tracks the frontend/API request and response shape.

The Local Agent API is not yet a separately frozen v1.0 API contract unless a
maintainer explicitly approves freezing it.

rc9 adds explicit surface classification in `docs/api_surface_classification.md`.
Post-freeze `/api/*` endpoints are not automatically v1.0 frozen. Preview APIs
may evolve under `api_contract_version: "0.1"` with docs, fixtures, and tests;
promotion requires a separate maintainer decision.
Endpoint additions use `docs/api_endpoint_addition_checklist.md`, and
classification changes use
`docs/api_change_requests/api_surface_classification_change_template.md`.

## Versioning rules

- Backward-compatible additions may occur in `api_contract_version` 0.1.
- Removing or renaming fields requires a new API contract version or explicit
  migration note.
- Safety flags must remain present and conservative.
- Preview endpoints may evolve but must remain documented.
- Breaking API changes require updates to `docs/api_migration_notes.md`.

## Current API guarantees

- No external solver by default.
- No external LLM by default.
- No proprietary solver by default.
- No production-grade validation claim.
- No formal convergence proof claim.

## Handoff checks

Frontend handoff guidance is documented in `docs/api_local_launch_guide.md`,
`docs/frontend_handoff_spec.md`, and `docs/api_curl_examples.md`. Fixture
consistency is checked by `scripts/check_api_fixtures.py`, and live API smoke
coverage is checked by `scripts/smoke_agent_api.sh`. These scripts preserve
`api_contract_version: "0.1"` and the same conservative safety defaults.
Frontend MVP smoke is checked by `scripts/smoke_frontend_mvp.sh`; demo fixture
mode remains explicitly not live validation.

## Frozen Surface Compatibility

`scripts/check_v1_0_frozen_surface_compatibility.py` guards the currently
frozen CLI/schema/adapter/workflow surface. Passing API fixtures or publishing
to PyPI later does not promote preview APIs into the frozen v1.0 contract.
Promotion requires a separate decision and manifest update.
