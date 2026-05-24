# CLI / API Parity

This document maps the documented CLI surface to the local Agent API readiness
surface for a future Agent Studio frontend. The API is local-first and does not
run external solvers, call external LLMs, require proprietary tools, or access
the network by default.

API response models are defined in `src/optical_spec_agent/api/models.py`, and
frontend fixture examples live under `examples/api/`. The current
`api_contract_version` is 0.1, and the API remains a
frontend-readiness / candidate API rather than a separately frozen v1.0 API
contract.
Local launch, frontend handoff, and curl examples are documented in
`docs/api_local_launch_guide.md`, `docs/frontend_handoff_spec.md`, and
`docs/api_curl_examples.md`.
Frontend MVP planning is documented in `docs/frontend_mvp_product_spec.md`,
`docs/frontend_information_architecture.md`, `docs/frontend_api_mapping.md`,
`docs/frontend_mvp_user_flows.md`,
`docs/frontend_mvp_acceptance_criteria.md`,
`docs/frontend_safety_policy.md`, and
`docs/frontend_mvp_implementation_plan.md`.
The implemented local MVP lives under `frontend/`, with run instructions in
`docs/frontend_mvp_runbook.md`.
Hardened frontend demo checks are documented in
`docs/frontend_mvp_qa_checklist.md` and exercised by
`scripts/smoke_frontend_mvp.sh`. Demo fixture mode is not live validation.

| CLI command | API endpoint | Parity status | Notes |
|---|---|---|---|
| `optical-spec --help` | `GET /api/health`, `GET /api/version` | Candidate-ready | API exposes service health and version/status metadata for frontend bootstrapping. |
| `optical-spec adapter-list --json` | `GET /api/adapters` | Candidate-ready | API returns adapter registry metadata, maturity summaries, and no-default-solver guarantees. |
| `optical-spec schema` | `GET /api/schema` | Candidate-ready | API returns the OpticalSpec JSON schema without network access. |
| `optical-spec parse ... --json` | `POST /api/parse` | Candidate-ready | API defaults to local heuristic/rule parsing and does not require an external LLM. |
| `optical-spec validate ...` | `POST /api/validate` | Candidate-ready | API validates inline specs or local repo paths with structured diagnostics. |
| `optical-spec workflow-plan ... --json` | `POST /api/workflow-plan` | Candidate-ready | API returns a local synchronous workflow preview and does not execute solvers. |
| `optical-spec adapter-generate ...` | `POST /api/adapter-preview` | Preview-ready | API returns preview content or artifact metadata only; it does not run the solver. |
| material catalog | `GET /api/materials`, `GET /api/materials/{material_id}` | API-first | Local preview material catalog; no production-grade optical constants claim. |
| material suggest | `POST /api/materials/suggest` | API-first | Local application-to-material hints; no network lookup. |
| optical design examples | `GET /api/examples`, `GET /api/examples/{example_id}` | API-first | Local bundled Example Gallery; examples load from `examples/optical_design/`. |
| agent collaboration | `POST /api/agent-trace` | API-first | Deterministic local sub-agent trace; no external LLM or solver call. |
| example collaboration | `POST /api/examples/{example_id}/agent-trace` | API-first | Builds an Agent Trace Timeline for a bundled example. |
| command-center task session | `POST /api/agent-session` | API-first | Natural language goal to optical intent, design case, plan, artifacts, permission gates, tool-call ledger, evidence, and next actions. |
| backend tool capabilities | `GET /api/tool-capabilities` | API-first | Reports internal tools, external solver detection, and disabled publication/release controls without executing solvers. |
| backend capability report | `GET /api/backend-capability-report` | API-first | Reports package, sub-agent, internal tool, calculator, design-case, and blocked action reality. |
| backend evidence summary | `GET /api/backend-evidence-summary` | API-first | Maintainer review summary for sub-agent reality, tool-call reality, calculators, design cases, diagnostics, adapter golden coverage, and blocked actions. |
| design case cross-checks | `GET /api/design-case-cross-checks` | API-first | Cross-checks bundled examples against expected calculator or adapter-trace behavior. |
| design requirement templates | `GET /api/design-requirements`, `POST /api/design-requirements/match` | API-first | Maps natural-language goals to optical language and expected backend tool calls. |
| application domain benchmarks | `GET /api/application-domain-benchmarks`, `POST /api/application-domain-benchmarks/{scenario_id}/evaluate`, `GET /api/application-domain-benchmark-results` | API-first | Evaluates positive, ambiguous, underconstrained, unsupported, and unsafe/blocked domain scenarios. |
| optical calculators | `POST /api/optics/thin-film`, `POST /api/optics/thin-film-spectrum`, `POST /api/optics/quarter-wave-ar`, `POST /api/optics/paraxial-lens`, `POST /api/optics/paraxial-system`, `POST /api/optics/two-lens-relay`, `POST /api/optics/gaussian-beam`, `POST /api/optics/gaussian-beam-series`, `POST /api/optics/gaussian-beam-focus`, `POST /api/optics/waveguide-estimate`, `POST /api/optics/waveguide-sweep`, `POST /api/optics/waveguide-single-mode-range`, `POST /api/optics/fiber-coupling`, `POST /api/optics/polarization-jones` | API-first | Local preview/design-assist calculators with sweeps and case helpers; no production-grade validation claim. |
| `optical-spec requirement-intake --json` | `POST /api/requirements/intake` | Preview-ready | Deterministic requirement intake with local lexical grounding; default `external_llm_called=false`. |
| `optical-spec requirement-review --json` | `POST /api/requirements/review` | Preview-ready | Merges user answers into a review-only draft `OpticalSpec`; incomplete drafts keep validation warnings and no solver/upload/tag/release action is performed. |
| `optical-spec material-validate --json` | `POST /api/materials/user-library/validate`, `POST /api/materials/user-library/merge` | Preview-ready | User materials are `user_must_verify=true` and do not silently override builtin records. |
| `optical-spec rag-search --json` | `POST /api/rag/search` | Preview-ready | Local lexical grounding only; not a correctness proof. |
| `optical-spec llm-providers --json` | `GET /api/llm/providers` | Preview-ready | Provider metadata only; no API keys returned and no external LLM call by default. |

## Shared boundaries

- External solvers are not run by default.
- External LLM access is not required by default.
- External LLM calls remain disabled by default; requirement intake returns
  warnings rather than calling a provider when opt-in gates are missing.
- Proprietary solvers are not required by default.
- Production-grade physical validation is not claimed.
- Formal convergence proof is not claimed.
- The frontend MVP uses this API as its backend surface and does not shell out
  directly to CLI commands.
- API versioning, request validation, and migration notes are documented in
  `docs/api_versioning_policy.md`, `docs/api_request_validation_contract.md`,
  and `docs/api_migration_notes.md`.
- `scripts/smoke_agent_api.sh` and `scripts/check_api_fixtures.py` provide
  local API smoke and fixture consistency checks without uploading, publishing,
  creating tags, or creating releases.
- `scripts/generate_backend_capability_report.py` and
  `scripts/smoke_backend_report.sh` provide backend capability reporting and
  design-case cross-check smoke without solver, LLM, upload, tag, or release
  actions.
- `scripts/check_adapter_native_golden.py` verifies five adapter-native
  source/monitor golden preview cases and strict metadata diffs against local
  API responses without solver, LLM, upload, tag, or release actions.
- `GET /api/adapter-native-golden-coverage` exposes the same adapter coverage
  matrix for backend-readiness consumers.
- `scripts/generate_backend_evidence_pack.py`,
  `scripts/smoke_backend_evidence_pack.sh`, and
  `GET /api/backend-evidence-summary` bundle backend evidence for maintainer
  review without solver, LLM, upload, tag, or release actions.
- Source/monitor inference is currently API/backend-only through
  `/api/optical-language/infer`, `/api/optical-language/diagnose`, and
  `/api/agent-session`; it remains local deterministic metadata, not executed
  solver monitor output.
- Observable diagnostics and adapter-native mapping are also API/backend-only
  through `/api/optical-language/observables/diagnose`,
  `/api/optical-language/adapter-mapping`, `/api/adapter-preview`, and
  `/api/agent-session`; these calls explain preview semantics without running
  Meep, MPB, Gmsh, Elmer, or Optiland.

## Application Domain Coverage

The rc8 backend now includes `GET /api/application-domains`,
`POST /api/application-domains/match`, and `GET /api/application-domain-cross-checks`.
These local-only endpoints connect ten preview domains to material suitability,
requirement templates, expected calculators/adapters, missing-input questions,
and deferred capability notes. They do not execute solvers, call external LLMs,
or claim production-grade physical validation.

`python scripts/evaluate_application_domain_benchmarks.py` and the
application-domain benchmark endpoints provide scenario-level evidence for
positive, ambiguous, underconstrained, unsupported, and unsafe/blocked requests
without changing the no-solver/no-LLM boundary.

## rc9 Classification Note

CLI/schema/adapter/workflow surfaces remain the narrower frozen contract.
Post-freeze `/api/*` endpoints are classified as candidate-stable, preview, or
maintainer-governance in `docs/api_surface_classification.md`; fixture parity
does not automatically promote preview APIs into the v1.0 frozen surface.
