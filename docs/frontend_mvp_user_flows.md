# Agent Studio Frontend MVP User Flows

## User Flow 0: Natural language goal to Agent Task Session

- User action: open Agent Command Center and enter a natural language optical
  design goal.
- API call: `POST /api/agent-session`.
- Expected response: optical intent summary, selected design case, plan steps,
  sub-agent trace, permission gates, artifacts, evidence, and recommended next
  actions.
- UI state: show a command-center task session with plan, blocked gates, local
  artifacts, final recommendation, diagnostics, and raw JSON.
- Safety boundary copy: "No external solver, external LLM, upload, tag, or
  release action is performed."

## User Flow 1: Natural language spec to preview artifact

- User action: paste a natural language optical task.
- API call: `POST /api/parse`.
- Expected response: parsed spec, diagnostics, assumptions, and recommended
  next actions.
- UI state: show parsed spec and diagnostic review panel.
- Safety boundary copy: "No external LLM was called."
- User action: validate parsed or edited spec.
- API call: `POST /api/validate`.
- Expected response: validation status, warnings, errors, and missing fields.
- UI state: show validation state and safe next step.
- Safety boundary copy: "No production-grade physical validation is claimed."
- User action: generate local workflow plan.
- API call: `POST /api/workflow-plan`.
- Expected response: workflow steps, risk flags, limitations, and public keys.
- UI state: show ordered workflow plan.
- Safety boundary copy: "No solver was executed."
- User action: preview adapter artifact.
- API call: `POST /api/adapter-preview`.
- Expected response: preview content and artifact summary.
- UI state: show generated preview in a read-only code pane.
- Safety boundary copy: "Preview artifact only."

## User Flow 2: JSON spec to adapter preview

- User action: paste JSON spec or select a local fixture.
- API call: `POST /api/validate`.
- Expected response: valid/needs-review status and diagnostics.
- UI state: show validation result next to the JSON editor.
- Safety boundary copy: "Formal convergence proof is not claimed."
- User action: inspect available adapters.
- API call: `GET /api/adapters`.
- Expected response: adapter registry summaries and maturity levels.
- UI state: show adapter matrix with status and limitations.
- Safety boundary copy: "No solver was executed."
- User action: preview selected adapter output.
- API call: `POST /api/adapter-preview`.
- Expected response: preview content and artifact summary.
- UI state: show preview content with warnings and limitations.
- Safety boundary copy: "Preview artifact only."

## User Flow 3: Readiness and evidence review

- User action: open dashboard.
- API call: `GET /api/readiness`.
- Expected response: public prerelease, main release draft, PyPI/TestPyPI
  status, public contract freeze status, and recommended next actions.
- UI state: show release/readiness summary.
- Safety boundary copy: "No PyPI or TestPyPI upload control is available in
  this MVP."
- User action: inspect validation evidence.
- API call: `GET /api/validation-evidence`.
- Expected response: evidence entries for Gmsh, Meep, MPB, Optiland, and Elmer
  deferred status.
- UI state: show evidence cards and report links.
- Safety boundary copy: "No production-grade physical validation is claimed."
- User action: review publication status.
- API call: `GET /api/readiness`.
- Expected response: PyPI published false, TestPyPI verified only for
  0.9.0rc6.dev0, and v1.0.0 not released.
- UI state: show publication gates as read-only status.
- Safety boundary copy: "No solver was executed."

## User Flow 4: Optical design orientation and sub-agent trace

- User action: open Example Gallery and choose `nanoparticle_plasmonics`.
- API call: `GET /api/examples`, `GET /api/examples/{example_id}`.
- Expected response: local example summary, spec, expected agent trace, material hints, adapter recommendation, workflow focus, and next actions.
- UI state: show example cards and selected detail payload.
- Safety boundary copy: "Examples are local preview workflows; no solver is executed."
- User action: open Material Library and inspect a local preview material.
- API call: `GET /api/materials`.
- Expected response: local preview material catalog and warning that material
  data is not production-grade optical constants.
- UI state: show searchable material cards and preview-only boundary.
- Safety boundary copy: "Material data is a local preview catalog, not production-grade optical constants."
- User action: request materials for nanoparticle plasmonics.
- API call: `POST /api/materials/suggest`.
- Expected response: preview material suggestions such as Au, Ag, SiO2, water, and air.
- UI state: show suggested materials and verification reminder.
- Safety boundary copy: "No external material database lookup was performed."
- User action: open Agent Collaboration and generate the example Agent Trace Timeline.
- API call: `POST /api/examples/{example_id}/agent-trace`.
- Expected response: SpecAgent, MaterialAgent, GeometryAgent, AdapterAgent,
  WorkflowAgent, EvidenceAgent, SafetyAgent, and RecommendationAgent steps with
  input summaries, output summaries, diagnostics, evidence refs, safety notes,
  and recommendations.
- UI state: show Agent Trace Timeline and final recommendation.
- Safety boundary copy: "Sub-agent collaboration is a local deterministic trace."

## User Flow 5: Requirement intake and local grounding

- User action: open Requirement Intake / 需求输入 and paste an English or
  Chinese optical requirement.
- API call: `POST /api/requirements/intake`.
- Expected response: detected language, application-domain candidates,
  extracted constraints, material references, missing inputs, recommended
  questions, retrieved local context, draft optical spec fields, confidence,
  conflicts, and safety flags.
- UI state: show draft/preview constraints, material references with
  `user_must_verify=true`, missing-input questions, local RAG contexts, draft
  optical spec fields, LLM audit metadata, redacted prompt preview, proposed
  LLM suggestions, conflicts, and raw JSON.
- Safety boundary copy: "External LLM is opt-in and disabled unless explicitly
  enabled by environment gates."
- Safety boundary copy: "LLM suggestions are proposed and not confirmed."
- User action: paste JSON, CSV, or text material records.
- API call: `POST /api/materials/user-library/validate` and
  `POST /api/materials/user-library/merge`.
- Expected response: parsed records, warnings, errors, conflicts, builtin
  count, user count, and merged count.
- UI state: show preview/design-assist material records and warning-styled
  merge conflicts rather than silently overwriting builtin materials.
- Safety boundary copy: "User material records are preview/design-assist data
  and must be verified by the user."
- User action: search local grounding context.
- API call: `POST /api/rag/search`.
- Expected response: source id, title, snippet, score, provenance, and
  metadata.
- UI state: show lexical retrieval evidence.
- Safety boundary copy: "Local RAG grounding is retrieval evidence, not a
  correctness proof."
- User action: answer missing-input questions and click "Apply answers to
  draft spec".
- API call: `POST /api/requirements/review`.
- Expected response: applied answers, remaining unanswered questions, merged
  constraints, conflicts, unmapped answers, draft `OpticalSpec` JSON,
  validation-preview warnings, provenance summary, recommended next actions,
  and explicit safety flags.
- UI state: show a review-only draft JSON preview, provenance, conflicts,
  incomplete-draft warnings, browser-side copy/download controls, and guarded
  validate/adapter/workflow preview actions.
- rc9+1 Phase 5d UI state: show backend `handoff_readiness` cards for Validate
  Preview, Adapter Preview, and Workflow Plan. The UI distinguishes `ok`,
  `warn`, `blocked`, and neutral `not_applicable`, and disabled preview buttons
  show blocker reasons and backend recommended next actions.
- Safety boundary copy: "Draft OpticalSpec export is review-only; no solver
  execution, upload, tag, release, or new external LLM call is performed."
- User action: inspect LLM provider status.
- API call: `GET /api/llm/providers`.
- Expected response: provider names, enabled flags, model names if configured,
  required environment-variable names, and warnings.
- UI state: show provider metadata without API keys and without triggering an
  external provider call.
- Safety boundary copy: "No solver, upload, tag, release, or external LLM call
  is performed by default."
