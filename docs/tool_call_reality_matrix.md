# Tool-call Reality Matrix

Current public prerelease: v0.9.0rc8. Current main development version:
`0.9.0rc9`.

This matrix records what the backend actually imports, calls, skips, or blocks.
It is intended to answer whether the Agent Studio sub-agents are real backend
functions or only frontend labels.

## Sub-agent Status

The current sub-agent roles are deterministic local roles represented in the
AgentTrace and AgentTaskSession builders:

| Role | Importable class? | Callable backend? | Executed in sample session? | Notes |
| --- | --- | --- | --- | --- |
| SpecAgent | no | yes, through `build_agent_task_session` / `build_agent_trace` | yes | Deterministic role, not an autonomous class. |
| MaterialAgent | no | yes, through local material catalog calls | yes | Uses `material_catalog.suggest`. |
| GeometryAgent | no | yes, through deterministic trace logic | yes | Produces scaffold-level geometry review. |
| AdapterAgent | no | yes, through adapter registry / preview planning | yes | Recommends open-source-first adapter paths. |
| WorkflowAgent | no | yes, through workflow-plan preview and calculators | yes | Does not execute solvers by default. |
| EvidenceAgent | no | yes, through validation evidence references | yes | Does not claim production-grade validation. |
| SafetyAgent | no | yes, through permission gates and ledger blocking | yes | Blocks solver/LLM/upload/tag/release by default. |
| RecommendationAgent | no | yes, through task-session recommendations | yes | Produces local next actions. |

Run `python scripts/audit_sub_agents.py` for the live audit. If
`OSA_SUB_AGENT_AUDIT_JSON=/tmp/audit.json` is set, the script writes a JSON
report.

For the fuller backend capability report, run
`python scripts/generate_backend_capability_report.py` or call
`GET /api/backend-capability-report`. That report records sub-agent execution,
internal tool calls, calculator reference-case status, design-case
cross-checks, and blocked external actions in one structured payload.
For a maintainer review pack that bundles the same evidence with adapter-native
golden coverage and review questions, run
`python scripts/generate_backend_evidence_pack.py` or call
`GET /api/backend-evidence-summary`.

## Internal Python Tools

| Tool | Called? | Default allowed? | Status |
| --- | --- | --- | --- |
| `requirements.match_template` | yes | yes | Maps natural-language goals to deterministic design requirement templates. |
| `requirements.extract_optical_intent` | yes | yes | Produces optical language summary fields without external LLM calls. |
| `material_catalog.suggest` | yes | yes | Executes local preview material suggestions. |
| `example_registry.load` | yes when an example matches | yes | Loads repo-local JSON examples. |
| `agent_trace.build` | yes | yes | Builds deterministic eight-role trace. |
| `workflow_plan.preview` | yes | yes | Builds local no-execute workflow preview. |
| `adapter_preview.generate` | yes | yes | Generates preview scaffold metadata/content only. |
| `backend_evidence_pack.generate` | yes through smoke script and API | yes | Bundles sub-agent, tool-call, calculator, design-case, source/monitor, and adapter golden evidence for maintainer review. |
| `optics.thin_film.calculate` | yes through API | yes | Single-wavelength transfer-matrix preview. |
| `optics.thin_film.spectrum` | yes for coating goals | yes | Wavelength sweep and quarter-wave AR preview. |
| `optics.paraxial.thin_lens` | yes through API | yes | Single thin-lens preview. |
| `optics.paraxial.two_lens_relay` | yes for lens goals | yes | Two-lens relay / ABCD preview. |
| `optics.gaussian_beam.propagate` | yes through API | yes | Single-distance Gaussian beam preview. |
| `optics.gaussian_beam.series` | yes for Gaussian beam goals | yes | Propagation series and focus preview. |
| `optics.waveguide.v_number` | yes through API | yes | Single slab V-number estimate. |
| `optics.waveguide.sweep` | yes for waveguide goals | yes | V-number sweep and single-mode range preview. |
| `backend_capability_report.generate` | yes through smoke/report script and API | yes | Reports importable/callable/executed backend reality. |
| `design_case_cross_checks.run` | yes through smoke/report script and API | yes | Verifies examples map to expected calculator or adapter trace behavior. |
| `optical_language.diagnose_observable` | yes through API and agent session | yes | Reports observable taxonomy, required inputs, and preview-vs-real-result boundaries. |
| `optical_language.map_source_monitor_to_adapter` | yes through API and agent session | yes | Maps source/monitor/observable intent to adapter-native preview semantics. |
| `adapter_native_golden.check` | yes through backend smoke script | yes | Verifies five adapter-native golden preview cases and strict metadata diffs without solver execution. |
| `adapter_native_golden.coverage_report` | yes through backend capability report and API | yes | Builds a machine-readable coverage matrix for Meep, MPB, Gmsh, Elmer, and Optiland golden preview cases. |
| `requirement_intake.run` | yes through API/CLI | yes | Deterministic draft intake with local lexical grounding; no external LLM call by default. |
| `requirement_intake.llm_prompt_audit` | yes through API/CLI | yes | Builds redacted prompt preview and audit metadata; mock provider is local-only and suggestions are proposed / not confirmed. |
| `user_material_library.validate` | yes through API/CLI | yes | Parses JSON/CSV/text user materials as `user_must_verify=true` preview records. |
| `user_material_library.merge` | yes through API | yes | Records conflicts with builtin materials without silently overwriting them. |
| `local_rag.search` | yes through API/CLI | yes | Local lexical retrieval only; not a correctness proof. |
| `llm_providers.metadata` | yes through API/CLI | yes | Reports provider scaffold metadata without returning API keys or calling providers. |
| `qwen_live_smoke_gate.check` | yes through local checker/tests | yes | Validates the manual-only Qwen/DashScope live-smoke gate without calling Qwen/DashScope. |
| `requirement_intake_benchmarks.evaluate` | yes through local script/tests | yes | Deterministic benchmark baseline; safety invariant failures hard fail, quality misses remain warnings. |
| `local_rag_quality.evaluate` | yes through local script/tests | yes | Deterministic lexical RAG quality baseline using current local source IDs only; not a correctness proof. |
| `requirement_intake_benchmarks.delta` | yes through committed report | yes | rc9+1 Phase 4b warning-reduction evidence; records parser/RAG improvements without relaxing safety invariants. |
| `requirement_review.review_requirement_answers` | yes through API/CLI/frontend | yes | Merges user answers into a review-only draft `OpticalSpec`; no solver, external LLM, upload, tag, or release action. |
| `requirement_review_handoff.evaluate` | yes through local script/tests | yes | Deterministic draft handoff matrix for validate, adapter-preview, and workflow-plan preview paths; `not_applicable` paths are not warnings or failures. |
| `requirement_handoff_helpers` | yes through local script/tests | yes | Draft-to-preview bridge helpers normalize already-present draft values, report blockers, and derive workflow-plan input from `draft_review_result`; no solver execution or field fabrication. |
| `requirement_review.handoff_readiness` | yes through local API/tests | yes | Backend source-of-truth readiness metadata rendered by Agent Studio; preview guidance only, no auto-run preview, no solver, no external LLM, no upload, no tag/release. |
| `solver_runtime.detect_all` | yes through API/CLI/tests | yes | Detects Gmsh, Meep, MPB, and Elmer runtimes with version checks only; no solver simulation is run. |
| `gmsh_smoke.dry_run` | yes through API/CLI/tests | yes | Writes a minimal `.geo` preview and evidence metadata without running Gmsh. |
| `gmsh_smoke.mock` | yes through API/CLI/tests | yes | Returns deterministic mocked mesh stats without running Gmsh. |

## External Solvers

External solvers may be detected for availability, but they are not executed by
default.

| Tool | Availability detection | Executed by default? |
| --- | --- | --- |
| Meep | Python import detection only | no |
| Gmsh | runtime registry plus Python import / executable detection only | no |
| MPB | executable detection only | no |
| ElmerSolver | executable detection only | no |
| Optiland | Python import detection only | no |

Phase 7A adds `GET /api/solvers/runtime`,
`POST /api/solvers/gmsh-smoke/dry-run`,
`POST /api/solvers/gmsh-smoke/mock`, `optical-spec solver-runtime`, and
`optical-spec gmsh-smoke`. API Gmsh smoke endpoints are dry-run/mock only; live
Gmsh is CLI/script-only and requires explicit env gates plus
`--i-understand-this-runs-local-solver`.

## Blocked Controls

The following are not exposed as backend Agent Studio actions:

- TestPyPI upload
- PyPI publication
- git tag creation
- GitHub release creation
- external LLM calls
- Qwen/DashScope live smoke without maintainer approval
- external solver execution

## Safety Contract

- No solver is executed by default.
- Gmsh dry-run/mock smoke does not run Gmsh.
- Gmsh live smoke is not exposed through the API and is not part of default CI,
  pytest, `make check`, or readiness.
- No external LLM is called by default.
- Qwen/DashScope live smoke is not run by CI, pytest, `make check`, or the
  readiness suite.
- Requirement intake and local RAG benchmark evaluators are local quality
  baselines. They do not call external LLMs, run live smoke, execute solvers,
  upload packages, or create/modify tags or releases.
- No upload is performed.
- No tag is created.
- No release is created.
- Optical calculators are preview/design-assist only.
- Calculator quality fields and reference cases are sanity checks only.
- Backend capability reports and design case cross-checks are preview/design-assist evidence only.
- Source/monitor inference and missing-input diagnostics are internal Python
  calls: `optical_language.infer_source_monitor` and
  `optical_language.diagnose_missing_inputs`.
- Observable diagnostics and adapter-native mapping are internal Python calls:
  `optical_language.diagnose_observable` and
  `optical_language.map_source_monitor_to_adapter`.
- Adapter-native golden checks are local fixture and metadata-diff checks only;
  they do not run adapter solvers.
- Adapter golden coverage reports summarize preview semantics coverage; they do
  not prove physical monitor results.
- Monitor definitions are preview metadata, not executed external solver monitor
  results.
- Production-grade physical validation is not claimed.
- Formal convergence proof is not claimed.

## Validation Maturity Tooling

`validation_maturity.build_summary` is now part of the backend capability
report path. It does not run a solver; it classifies existing evidence levels
and preview boundaries. `scripts/audit_validation_claims.py` is the paired
claim-audit tool and is included in backend smoke scripts.

## Backend evidence invariant checker

`scripts/check_backend_evidence_invariants.py` is now part of the local backend
guardrail system. It reads local manifests, docs, API fixture manifests, and
application benchmark results to detect evidence drift without invoking solver,
upload, tag, release, or external LLM actions.
