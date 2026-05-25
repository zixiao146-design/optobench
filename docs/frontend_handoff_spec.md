# Frontend Handoff Spec

## Purpose

Defines what the Agent Studio Frontend MVP can rely on today.
Frontend MVP planning is documented in `docs/frontend_mvp_product_spec.md`,
`docs/frontend_information_architecture.md`, `docs/frontend_api_mapping.md`,
`docs/frontend_mvp_user_flows.md`,
`docs/frontend_mvp_acceptance_criteria.md`,
`docs/frontend_safety_policy.md`, and
`docs/frontend_mvp_implementation_plan.md`.
The implemented local MVP lives under `frontend/`, with run instructions in
`docs/frontend_mvp_runbook.md`.
The hardened MVP includes loading, empty, error, and API disconnected states.
When the API is unavailable, demo fixture mode keeps the UI navigable but is
explicitly marked as not live validation.
The interaction polish layer adds fixture loading buttons, API mode indicators,
diagnostics panels, recommended action panels, and collapsible JSON payloads.

## API base

- Local base URL: `http://127.0.0.1:8000`
- API contract version: 0.1
- Package version: 0.9.0rc9
- UI languages: English and 中文
- Language preference key: `agent-studio-language`
- API JSON field names and adapter tool names remain untranslated.

## Frontend-ready endpoints

| Endpoint | Frontend use case | Request fixture | Response fixture | Safety notes |
|---|---|---|---|---|
| `GET /api/health` | Boot check and service availability. | none | `examples/api/health_response.json` | No solver, LLM, network, upload, tag, or release action. |
| `GET /api/version` | Show package/API/public-release status. | none | `examples/api/version_response.json` | Reports PyPI not published and TestPyPI verified only for 0.9.0rc6.dev0. |
| `GET /api/adapters` | Populate adapter matrix. | none | `examples/api/adapters_response.json` | Adapter discovery only; no solver execution. |
| `GET /api/schema` | Render schema-aware spec editor hints. | none | `examples/api/schema_response.json` | Local schema only; no network. |
| `POST /api/parse` | Convert text into a local preview spec. | `examples/api/parse_request_heuristic.json` | `examples/api/parse_response_heuristic.json` | Uses heuristic/rule parser by default; no external LLM. |
| `POST /api/validate` | Validate inline or local-path specs. | `examples/api/validate_request_minimal.json` | `examples/api/validate_response_minimal.json` | Local validation only; no production-grade physical validation claim. |
| `POST /api/workflow-plan` | Render local workflow plan. | `examples/api/workflow_plan_request.json` | `examples/api/workflow_plan_response.json` | Preview plan only; `external_solver_executed=false`. |
| `POST /api/adapter-preview` | Show generated artifact preview. | `examples/api/adapter_preview_gmsh_request.json` | `examples/api/adapter_preview_gmsh_response.json` | Generates preview content only; does not run the solver. |
| `GET /api/validation-evidence` | Render validation evidence summary. | none | `examples/api/validation_evidence_response.json` | Evidence summary only; no production-grade claim. |
| `GET /api/readiness` | Render release/readiness status and next steps. | none | `examples/api/readiness_response.json` | Reports PyPI not published and no v1.0.0 release. |
| `POST /api/requirements/intake` | Draft requirement intake with local lexical grounding. | `examples/api/requirement_intake_request.json` | `examples/api/requirement_intake_response.json` | Preview only; default `external_llm_called=false`, no solver, upload, tag, or release action. |
| `POST /api/requirements/review` | Merge user answers into a review-only draft `OpticalSpec`. | `examples/api/requirement_review_request.json` | `examples/api/requirement_review_response.json` | Incomplete drafts keep warnings; no solver, upload, tag, release, or new LLM call. |
| `POST /api/materials/user-library/validate` | Validate user-supplied material records. | `examples/api/user_material_validate_request.json` | `examples/api/user_material_validate_response.json` | User materials are `user_must_verify=true` and not production material database records. |
| `POST /api/materials/user-library/merge` | Merge builtin and user materials with conflicts. | `examples/api/user_material_merge_request.json` | `examples/api/user_material_merge_response.json` | Builtin materials are not silently overwritten. |
| `POST /api/rag/search` | Search local lexical grounding context. | `examples/api/rag_search_request.json` | `examples/api/rag_search_response.json` | Local grounding only; not a correctness proof. |
| `GET /api/llm/providers` | Show provider metadata. | none | `examples/api/llm_providers_response.json` | API keys are never returned; external LLM calls are disabled by default. |

The additional fixture
`examples/api/requirement_intake_llm_mock_response.json` demonstrates the local
`mock_openai_compatible` path. It is proposed / not confirmed, performs no
network call, and does not contain API key values.

## Frontend screens mapped to endpoints

- Spec input screen -> `POST /api/parse` and `POST /api/validate`
- Adapter matrix -> `GET /api/adapters` and `GET /api/validation-evidence`
- Workflow plan -> `POST /api/workflow-plan`
- Artifact preview -> `POST /api/adapter-preview`
- Readiness/status -> `GET /api/readiness`
- Evidence view -> `GET /api/validation-evidence`
- Requirement intake -> `POST /api/requirements/intake`
- Requirement review -> `POST /api/requirements/review`
- User materials -> `POST /api/materials/user-library/validate` and
  `POST /api/materials/user-library/merge`
- Grounding search -> `POST /api/rag/search`
- LLM provider settings -> `GET /api/llm/providers`

## Implemented MVP

- React + Vite + TypeScript frontend app exists under `frontend/`.
- It uses `VITE_API_BASE_URL` and defaults to `http://127.0.0.1:8000`.
- It calls the Local Agent API rather than shelling out to the CLI.
- It includes Dashboard, Spec Input, Adapter Matrix, Workflow Plan, Artifact
  Preview, Validation Evidence, System Status, and Requirement Intake views.
- rc9+1 Phase 2 integrates the Phase 1 requirement-intake APIs into Agent
  Studio. The Requirement Intake workspace renders extracted constraints,
  material references, missing-input questions, local RAG contexts, draft
  optical spec fields, user material validation/merge results, and external
  LLM provider metadata.
- The Requirement Intake workspace defaults to `use_external_llm=false`, shows
  `external_llm_called=false`, `external_solver_executed=false`, and
  `upload_performed=false`, and contains no solver, upload, tag, or release
  controls.
- User material records are preview/design-assist data with
  `user_must_verify=true`. Local RAG grounding is retrieval evidence, not a
  correctness proof; provider metadata does not expose API keys.
- rc9+1 Phase 3a adds LLM opt-in hardening in the Requirement Intake workspace:
  confirmation copy, a default-off user-material-details prompt checkbox,
  LLM audit metadata, redacted prompt preview, proposed suggestions, and
  conflict display. It still does not call external LLMs by default.
- rc9+1 Phase 3b prepares a manual-only Qwen/DashScope live-smoke gate outside
  the frontend. Agent Studio may continue to display provider metadata, but it
  must not expose a live-smoke execution control or API key entry field.
- rc9+1 Phase 5 adds a review workflow after intake: users can answer missing
  questions, apply answers to a review-only draft `OpticalSpec`, inspect
  validation-preview warnings, provenance, conflicts, and unmapped answers, and
  use browser-side copy/download JSON controls. Validate, adapter-preview, and
  workflow-plan handoff remain guarded preview actions.
- rc9+1 Phase 5d adds handoff readiness cards to the review flow. The frontend
  renders backend `handoff_readiness` directly, including `ok`, `warn`,
  `blocked`, and neutral `not_applicable` states, blocker reasons, missing
  fields, and recommended next actions. Fixture mode may display stored
  readiness but must not auto-run validate, adapter-preview, or workflow-plan.
- Local RAG grounding is retrieval evidence, not a correctness proof.
- Provider metadata does not expose API keys.
- It includes shared `LoadingState`, `EmptyState`, `ErrorState`,
  `SafetyNotice`, `ApiDisconnectedNotice`, `ApiModeIndicator`,
  `DiagnosticsPanel`, `RecommendedActions`, and `DemoModeBanner` components.
- It can fall back to demo fixtures for local walkthroughs without live API
  validation.
- It includes fixture loading buttons for Spec Input, Workflow Plan, and
  Artifact Preview. Loading fixtures fills local forms but does not call the
  API until submitted.
- It includes a guided quickstart demo panel and quickstart completion
  checklist for first-time users.
- Quickstart setup/run docs and scripts are `docs/quickstart.md`,
  `docs/quickstart.zh-CN.md`, `scripts/bootstrap_demo_env.sh`, and
  `scripts/run_quickstart_demo.sh`.
- Optional Playwright visual smoke is documented in
  `docs/frontend_visual_smoke_plan.md` and
  `docs/frontend_visual_smoke_runbook.md`.
- Visual smoke remains manual and is not part of the default release gate.
- The local demo package is documented in `docs/agent_studio_demo_runbook.md`,
  `docs/agent_studio_demo_checklist.md`,
  `docs/agent_studio_demo_storyboard.md`, and
  `docs/agent_studio_demo_troubleshooting.md`; the wrapper script is
  `scripts/demo_agent_studio.sh`.

## Not implemented beyond MVP

- No session history.
- No login.
- No cloud backend.
- No default solver execution.
- No default external LLM.
- No PyPI/TestPyPI upload controls.
- No tag/release controls.
- No demo workflow uploads packages, publishes PyPI/TestPyPI, creates tags, or
  creates GitHub releases.
