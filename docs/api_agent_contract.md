# Local Agent API Contract

## Purpose

This API prepares a local-first Agent Studio backend. It exposes spec parsing,
validation, adapter discovery, workflow planning, artifact preview, validation
evidence, and readiness status without requiring network access, external
solvers, external LLMs, or proprietary tools by default.

## Current state

- Current public prerelease: v0.9.0rc8
- Current package version: 0.9.0rc9
- v1.0 public contract freeze: approved
- API readiness: in progress
- API status: frontend-readiness / candidate API
- `api_contract_version`: 0.1
- API response models: available in `src/optical_spec_agent/api/models.py`
- API examples and frontend fixtures: `examples/api/`
- API versioning policy: `docs/api_versioning_policy.md`
- API request validation contract: `docs/api_request_validation_contract.md`
- API migration notes: `docs/api_migration_notes.md`
- Local launch guide: `docs/api_local_launch_guide.md`
- Frontend handoff spec: `docs/frontend_handoff_spec.md`
- Curl examples: `docs/api_curl_examples.md`
- Frontend MVP planning:
  `docs/frontend_mvp_product_spec.md`,
  `docs/frontend_information_architecture.md`,
  `docs/frontend_api_mapping.md`, `docs/frontend_mvp_user_flows.md`,
  `docs/frontend_mvp_acceptance_criteria.md`,
  `docs/frontend_safety_policy.md`, and
  `docs/frontend_mvp_implementation_plan.md`
- Live fixture consistency check: `scripts/check_api_fixtures.py`
- API smoke script: `scripts/smoke_agent_api.sh`
- Frontend MVP implementation: available under `frontend/`
- Frontend MVP runbook: `docs/frontend_mvp_runbook.md`
- Frontend MVP QA checklist: `docs/frontend_mvp_qa_checklist.md`
- Frontend MVP smoke script: `scripts/smoke_frontend_mvp.sh`
- Optional Playwright visual smoke:
  `docs/frontend_visual_smoke_runbook.md` and
  `scripts/smoke_frontend_visual.sh`
- PyPI: not published

The Local Agent API is not yet a separately frozen v1.0 API contract unless a
maintainer explicitly approves freezing it.

## rc9 Surface Classification

- Core Local Agent API endpoints are candidate-stable under
  `api_contract_version: "0.1"`.
- Application-domain, calculator, material diagnostics, optical-language,
  optional-solver readiness, and validation-maturity endpoints are preview
  surfaces unless explicitly promoted.
- Backend capability and evidence endpoints are maintainer-governance surfaces.
- See `docs/api_surface_classification.md` and
  `docs/preview_api_policy.md`.
- API additions, removals, classification changes, promotions, deprecations,
  and renames follow `docs/api_change_governance.md`.
- Preview-to-candidate and candidate-to-frozen promotion follow
  `docs/api_contract_promotion_workflow.md`; promotion is never automatic.

## Default guarantees

- No external solver execution by default.
- No external LLM call by default.
- No proprietary solver dependency.
- No network dependency for documented local examples.
- No production-grade physical validation claim.
- No formal convergence proof claim.
- Local synchronous preview only unless explicitly extended.

## Candidate API endpoints

- `GET /api/health`
- `GET /api/version`
- `GET /api/adapters`
- `GET /api/schema`
- `POST /api/parse`
- `POST /api/validate`
- `POST /api/workflow-plan`
- `POST /api/adapter-preview`
- `GET /api/validation-evidence`
- `GET /api/readiness`
- `GET /api/examples`
- `GET /api/examples/{example_id}`
- `POST /api/examples/{example_id}/agent-trace`
- `GET /api/design-requirements`
- `GET /api/design-requirements/{template_id}`
- `POST /api/design-requirements/match`
- `GET /api/materials`
- `GET /api/materials/{material_id}`
- `POST /api/materials/suggest`
- `POST /api/materials/diagnose`
- `POST /api/materials/user-library/validate`
- `POST /api/materials/user-library/merge`
- `POST /api/requirements/intake`
- `POST /api/requirements/review`
- `POST /api/rag/search`
- `GET /api/llm/providers`
- `POST /api/agent-trace`
- `POST /api/agent-session`

The design requirements endpoints expose deterministic natural-language goal
matching for seven optical design templates. They make the natural language ->
optical language -> design case -> expected tool calls path explicit without
calling an external LLM.

The requirement-intake, user-material-library, local-RAG, and LLM-provider
metadata endpoints are preview surfaces. Requirement intake returns draft
optical spec fields, missing-input questions, local lexical grounding, and
safety flags. User material records are `user_must_verify=true` and do not
silently override builtin material records. Local RAG is lexical grounding, not
a correctness proof. The LLM provider endpoint returns metadata only and never
returns API keys. These endpoints do not call external LLMs by default, do not
run solvers, do not upload packages, and do not create tags or releases.
Requirement review merges user answers into a review-only draft `OpticalSpec`.
It keeps incomplete-draft validation warnings, preserves unknown fields in
`unmapped_answers`, records deterministic/user conflicts, and exposes explicit
no-solver/no-upload/no-tag-release safety flags.

rc9+1 Phase 3a extends requirement intake with `prompt_policy_version`,
`llm_call_audit`, `redacted_prompt_preview`, proposed `llm_suggestions`, and
conflict records. The mock OpenAI-compatible provider is local-only and used
for tests/fixtures; real provider calls remain opt-in and environment-gated.
User material details are not included in LLM prompts unless explicitly
requested.

## Response shape principles

- JSON only.
- Include `api_contract_version`.
- Include `status`.
- Include diagnostics and warnings where relevant.
- Include `external_solver_executed=false` by default.
- Include `external_llm_required=false` by default.
- Include `proprietary_solver_required=false` by default.
- Include `production_grade_validation_claimed=false`.
- Include `formal_convergence_proof_claimed=false`.
- Include `recommended_next_actions` where appropriate.
- Use documented response models for health, version, adapters, schema, parse,
  validate, workflow-plan, adapter-preview, validation evidence, readiness, and
  error responses.

## Error behavior

Stable API error behavior is documented in `docs/api_error_model.md`. Error
responses include `api_contract_version`, `status: error`, `error_code`,
`message`, diagnostics, recommended next actions, and the same conservative
safety flags. Request validation behavior is documented in
`docs/api_request_validation_contract.md`.

## Frontend readiness

Frontend Agent Studio calls this API rather than shelling out to the CLI
directly. The first local MVP is implemented under `frontend/` and uses the
`examples/api/` fixtures for local mock data and contract checks.

rc9+1 Phase 2 adds an Agent Studio Requirement Intake / 需求输入 workspace that
calls the Phase 1 preview APIs from the frontend. The workspace renders draft
requirement-intake constraints, material references, missing-input questions,
local RAG contexts, draft optical spec fields, user-material validation and
merge results, and external LLM provider metadata. It defaults to
`use_external_llm=false`, does not show API key values, and does not run
solvers, upload packages, create tags, or create releases.

rc9+1 Phase 5 extends that workspace with a missing-question answer form,
draft `OpticalSpec` JSON preview, provenance summary, conflict panel,
unmapped-answer warnings, and guarded validate/adapter/workflow preview
handoff. Copy/download JSON controls are browser-side only and do not write to
the repository or backend by default.

rc9+1 Phase 5d adds `handoff_readiness` to `POST /api/requirements/review`.
This field is the source of truth for Agent Studio handoff cards and button
guards. It reports validate, adapter-preview, and workflow-plan readiness as
`ok`, `warn`, `blocked`, or `not_applicable` with blockers, missing fields, and
next actions. It is preview guidance only and does not run solvers, call
external LLMs, upload, or perform tag/release actions.

## Handoff readiness

The local launch guide, frontend handoff spec, curl examples, API smoke script,
and live fixture consistency script are now part of the API readiness package.
They help a future frontend developer run the backend locally, copy documented
curl calls, and check that `examples/api/` fixtures still match the live API
top-level response shape. These checks do not run solvers, call external LLMs,
upload packages, create tags, or create releases.

Frontend MVP implementation now exists under `frontend/`. It is local-first,
uses `VITE_API_BASE_URL`, and does not include solver execution, external LLM,
upload, publish, tag, release, login, cloud, or production deployment controls.
The hardened MVP includes loading, empty, error, API disconnected, and demo
fixture states. Demo fixture mode is explicitly not live validation.
Optional Playwright visual smoke is manual-only and verifies local rendering
and safety copy without changing the API contract or release gate.

## Optical Design Domain Expansion

API contract version `0.1` now includes local preview endpoints for optical
design domain assistance:

- `GET /api/materials`
- `GET /api/materials/{material_id}`
- `POST /api/materials/suggest`
- `GET /api/examples`
- `GET /api/examples/{example_id}`
- `POST /api/examples/{example_id}/agent-trace`
- `POST /api/agent-trace`

These endpoints are frontend-readiness / candidate API surfaces. They do not
run external solvers, do not call external LLMs, do not access external material
databases, do not upload packages, and do not create tags/releases. Material
records are local preview/design-assist hints, not production-grade optical
constants. Example Gallery responses load only local `examples/optical_design`
files. The Agent Trace Timeline is deterministic local collaboration
visibility, not autonomous external agent execution.

## Agent Command Center

API contract version `0.1` also includes the task-driven command-center
endpoint:

- `POST /api/agent-session`
- `GET /api/tool-capabilities`
- `POST /api/optics/thin-film`
- `POST /api/optics/thin-film-spectrum`
- `POST /api/optics/quarter-wave-ar`
- `POST /api/optics/paraxial-lens`
- `POST /api/optics/paraxial-system`
- `POST /api/optics/two-lens-relay`
- `POST /api/optics/gaussian-beam`
- `POST /api/optics/gaussian-beam-series`
- `POST /api/optics/gaussian-beam-focus`
- `POST /api/optics/waveguide-estimate`
- `POST /api/optics/waveguide-sweep`
- `POST /api/optics/waveguide-single-mode-range`
- `POST /api/optics/fiber-coupling`
- `POST /api/optics/polarization-jones`
- `GET /api/backend-capability-report`
- `GET /api/backend-evidence-summary`
- `GET /api/design-case-cross-checks`
- `GET /api/adapter-native-golden-coverage`

The fiber-coupling and polarization endpoints include reference sanity evidence
through `quality.reference_case` for perfect Gaussian overlap, offset/tilt
loss, Malus-like polarizer projection, and waveplate phase/rotation previews.
These fields are preview/design-assist evidence only and do not authorize
external solver execution.

This endpoint turns a natural language optical design goal into a
deterministic local Agent Task Session: optical intent, selected design case, material
suggestions, adapter recommendation, workflow plan steps, artifacts, evidence,
permission gates, a tool-call ledger, and recommended next actions. It reuses
the local material catalog, local example registry, deterministic sub-agent
trace, and preview optical calculators when applicable. Calculator-backed cases
now include thin-film spectrum and quarter-wave AR previews, Gaussian beam
series/focus previews, paraxial system and two-lens relay previews, and
waveguide sweep/single-mode range previews, plus scalar Gaussian mode-overlap
fiber coupling previews and ideal Jones-calculus polarization previews.
`/api/tool-capabilities` reports
internal tools, external solver availability detection, and disabled
publication/release controls without executing external tools. The optics
endpoints provide preview/design-assist calculations only. These endpoints do
not call an external LLM, do not execute a solver, do not access the network,
do not upload packages, and do not create tags/releases.

Calculator responses expose explicit `quality`, `warnings`, `assumptions`, and
`limitations` fields. The current quality level is
`sanity_checked_preview`; reference-case formulas are documented in
`docs/optical_calculator_reference_cases.md`. These fields improve numeric
sanity evidence without changing the no-production-validation boundary.

The backend-readiness report endpoints add maintainer-facing proof of backend
reality. `GET /api/backend-capability-report` returns package status,
sub-agent execution status, internal tool import/call/execution status,
calculator quality/reference-case status, design-case cross-check summaries,
and blocked external actions. `GET /api/backend-evidence-summary` returns a
maintainer review summary that bundles sub-agent reality, tool-call reality,
calculator evidence, design-case cross-checks, source/monitor diagnostics,
adapter-native golden coverage, and blocked/deferred capabilities.
`GET /api/design-case-cross-checks` verifies
bundled optical design examples against expected calculator or adapter-trace
behavior. These endpoints do not run external solvers, call external LLMs,
upload packages, create tags/releases, or claim production-grade physical
validation.

`POST /api/optical-language/infer`,
`POST /api/optical-language/diagnose`,
`POST /api/optical-language/observables/diagnose`, and
`POST /api/optical-language/adapter-mapping` expose source/monitor/observable
metadata, missing-input diagnostics, observable taxonomy, and adapter-native
preview semantics. `POST /api/agent-session` includes the same `source_model`,
`monitor_model`, `optical_language_diagnostics`, `observable_diagnostics`, and
`adapter_source_monitor_mapping` fields plus ledger entries for
`optical_language.infer_source_monitor`,
`optical_language.diagnose_missing_inputs`,
`optical_language.diagnose_observable`, and
`optical_language.map_source_monitor_to_adapter`. Monitor definitions are
preview-only metadata, not external solver monitor results.
Adapter-native golden fixtures under `examples/adapter_native_golden/` and
`examples/api/adapter_native_golden_*_response.json` lock expected preview
semantics for Meep, MPB, Gmsh, Elmer, and Optiland without running solvers.
`GET /api/adapter-native-golden-coverage` exposes a machine-readable coverage
matrix, and the backend capability report includes the same
`adapter_native_golden_coverage` section. The matrix records strict metadata
diff status, native mapping terms, preview-only flags, and the fact that real
solver results still require explicit solver execution.

## Application Domain Coverage

The rc8 backend now includes `GET /api/application-domains`,
`POST /api/application-domains/match`, and `GET /api/application-domain-cross-checks`.
These local-only endpoints connect ten preview domains to material suitability,
requirement templates, expected calculators/adapters, missing-input questions,
and deferred capability notes. They do not execute solvers, call external LLMs,
or claim production-grade physical validation.

Application-domain scenario evidence is exposed through
`GET /api/application-domain-benchmarks`,
`GET /api/application-domain-benchmarks/{scenario_id}`,
`POST /api/application-domain-benchmarks/{scenario_id}/evaluate`, and
`GET /api/application-domain-benchmark-results`. These endpoints evaluate
positive, ambiguous, underconstrained, unsupported, and unsafe/blocked goals
without executing solvers or calling external LLMs.

## Validation Maturity Endpoint

`GET /api/backend-validation-maturity` returns conservative maturity records,
a summary, preview-boundary copy, and safety flags. It classifies calculators as
`sanity_checked_preview`, application-domain benchmarks as
`benchmark_checked_preview`, adapter/source-monitor mapping as
`fixture_guarded_preview`, and the material library as user-must-verify preview
data. It does not execute solvers, call external LLMs, or change the no
production-grade validation boundary.

## Frozen Surface Compatibility

The Local Agent API remains classified rather than automatically frozen. The
v1.0 frozen public surface is guarded separately by
`scripts/check_v1_0_frozen_surface_compatibility.py`, which checks the console
script, documented CLI commands, core schema public fields, adapter registry
names, `adapter-list --json`, `workflow-plan --json`, package version
semantics, and no-default solver/LLM/proprietary guarantees. Preview and
maintainer-governance endpoints remain outside the frozen contract unless
explicitly promoted.
