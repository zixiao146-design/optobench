# Agent Studio Frontend MVP Product Spec

## Purpose

Agent Studio Frontend MVP is a local-first web interface that visualizes the
existing Local Agent API workflow: spec input, parsing, validation, adapter
selection, workflow planning, artifact preview, validation evidence, and
readiness status.

## Current status

- Current GitHub Release/prerelease: v0.9.0rc9
- Current package version: 0.9.0rc9
- API contract version: 0.1
- Frontend implementation: MVP implemented under `frontend/`
- PyPI: not published
- v1.0.0: not released
- rc9+1 Phase 2: Requirement Intake frontend integration implemented as a
  preview workspace.
- rc9+1 Phase 3a: External LLM prompt/redaction/audit hardening is exposed as
  opt-in confirmation UI, redacted prompt preview, audit metadata, proposed
  suggestions, and conflict display.

## MVP goals

- Make the project feel like an agent by guiding the user through local spec
  interpretation, validation, planning, and review.
- Expose spec parsing and validation visually.
- Show adapter maturity and validation evidence.
- Show workflow plan steps.
- Show generated preview artifacts.
- Show validation boundaries.
- Show recommended next actions.
- Provide a polished guided quickstart demo for first-time local users.
- Show a quickstart success / next-action experience.
- Provide a Requirement Intake workspace for natural-language requirements,
  user material validation/merge, local RAG grounding, and external LLM
  provider metadata.
- Preserve the no-default-solver and no-default-LLM policy.
- Support English / 中文 UI switching for local demos while preserving stable
  English API JSON field names, adapter tool names, package metadata, and
  `api_contract_version`.

## MVP non-goals

- No cloud backend.
- No login system.
- No production deployment.
- No external solver execution by default.
- No external LLM call by default.
- No proprietary solver dependency.
- No production-grade validation claim.
- No formal convergence proof.
- No complex 3D visualization.
- No optimization dashboard.
- No multi-user session system.

## Primary users

- Optical researcher evaluating local workflow preview.
- Developer testing adapters.
- Maintainer reviewing validation evidence.
- Future frontend user needing guided workflow.

## Success criteria

- User can input or paste spec text or JSON.
- User can validate spec.
- User can see adapter matrix.
- User can generate workflow plan.
- User can preview adapter artifact.
- User can see validation evidence.
- User can see readiness and publication status.
- User can enter English or Chinese requirements and review draft constraints,
  material references, missing questions, draft optical spec fields, local RAG
  contexts, and safety flags.
- User can validate and merge pasted JSON/CSV/text material records while
  seeing `user_must_verify=true` and conflicts.
- User can inspect external LLM provider metadata without seeing API keys or
  triggering a provider call.
- User can inspect LLM audit metadata and redacted prompt preview when external
  LLM is requested; suggestions remain proposed / not confirmed.
- All views preserve safety boundary language.

## Implementation status

- React + Vite + TypeScript scaffold exists in `frontend/`.
- Frontend API client calls only the configured local API base URL and `/api/*`
  endpoints.
- The MVP includes dashboard/readiness, spec input, adapter matrix, workflow
  plan, artifact preview, validation evidence, system status, Agent Command
  Center, and Requirement Intake views.
- The Requirement Intake view wires Phase 1 APIs into Agent Studio:
  `POST /api/requirements/intake`,
  `POST /api/materials/user-library/validate`,
  `POST /api/materials/user-library/merge`, `POST /api/rag/search`, and
  `GET /api/llm/providers`.
- Requirement Intake is preview-only: `use_external_llm=false` by default,
  user materials are preview/design-assist and must be verified by the user,
  local RAG is retrieval evidence not a correctness proof, and provider
  metadata never exposes API keys. The provider metadata never exposes API keys
  boundary is part of the Phase 2 frontend acceptance surface.
- Phase 3a keeps the external LLM request checkbox default-off and adds a
  default-off user-material-details prompt checkbox. User material details are
  not sent to prompts unless explicitly selected; no real network provider call
  is required for the mock preview path.
- No PyPI/TestPyPI upload controls, tag/release controls, solver-run controls,
  external LLM call buttons, login, cloud backend, or production deployment are
  included. The Requirement Intake workspace includes only a default-off
  external LLM request checkbox that remains governed by backend environment
  gates.
- Loading, empty, error, API disconnected, and demo fixture states are included
  for local demos and continued development.
- Demo fixture mode is labeled as not live validation.
- Fixture loading buttons exist for spec input, workflow plan, and adapter
  preview forms; loading a fixture does not call the API until submitted.
- API mode indicators, diagnostics panels, recommended action panels, and
  collapsible JSON panels are included for live API ergonomics.
- A guided quickstart panel and completion checklist are included on the
  dashboard to make the first-run experience feel agent-like.
- `docs/quickstart.md`, `docs/quickstart.zh-CN.md`,
  `scripts/bootstrap_demo_env.sh`, and `scripts/run_quickstart_demo.sh` provide
  the user-facing onboarding path.
- Optional Playwright visual smoke is documented in
  `docs/frontend_visual_smoke_plan.md` and
  `docs/frontend_visual_smoke_runbook.md`.
- Playwright visual smoke is manual/optional and is not part of the default
  release gate.
- Run instructions are documented in `docs/frontend_mvp_runbook.md`.

## Optical Design Domain Expansion

The MVP now includes an Example Gallery page, a Material Library page, and an
Agent Collaboration / Agent Trace Timeline page. It also includes an Agent
Command Center page that turns a natural language optical design goal into a
task session with optical intent, design case, agent plan, artifacts,
permission gates, evidence, and next actions.
The Example Gallery loads bundled examples from `examples/optical_design/` and
connects each case to material suggestions, adapter recommendations, workflow
plans, previews, evidence, and next actions.
The Material Library presents a local preview catalog and application-oriented
suggestions. The Agent Collaboration page renders SpecAgent, MaterialAgent,
GeometryAgent, AdapterAgent, WorkflowAgent, EvidenceAgent, SafetyAgent, and
RecommendationAgent as a visible timeline with input/output/diagnostics/evidence/recommendations.
These features preserve no
default solver execution, no external LLM calls, no production-grade physical
validation claim, and no formal convergence proof claim.
