# Requirement Intake

Requirement intake is a preview, local-first design-assist surface for turning
free-form optical design or simulation requests into structured draft fields,
missing-input questions, material references, and local grounding evidence.

It is not a release gate, not a solver execution path, and not a physical
correctness claim.

## Default Behavior

- The deterministic parser runs first and does not call an external LLM.
- Local RAG grounding is lexical and local by default.
- `external_llm_called=false` by default.
- `external_solver_executed=false` by default.
- `upload_performed=false` by default.
- Tag and release actions are disabled.

The parser recognizes common English and Chinese optical phrases, including
wavelength units such as `nm`, `um`, `micron`, `微米`, and `纳米`; material
mentions such as silicon, SiO2, silica, Au, Ag, TiO2, glass, air, and water;
solver hints such as Meep, MPB, Gmsh, Elmer, Optiland, FDTD, FEM, and ray
tracing; and application hints such as waveguide, thin film, AR coating, fiber
coupling, polarization, plasmonics, nanoparticle, photonic crystal, lens, and
metasurface.

## Outputs

The intake result includes:

- extracted constraints with `confirmed`, `inferred`, `missing`, or
  `ambiguous` status;
- material references with provenance and `user_must_verify=true`;
- missing inputs and recommended questions;
- retrieved local context when `use_rag=true`;
- LLM suggestions only when an explicitly enabled provider is available;
- conflicts between deterministic extraction, user materials, and LLM
  suggestions;
- `prompt_policy_version`, `llm_call_audit`, and redacted prompt preview
  metadata for opt-in LLM auditability;
- draft optical spec fields marked as proposed.

LLM output is always draft/proposed/inferred. It is never marked as confirmed
and cannot silently overwrite deterministic constraints.

## API and CLI

- `POST /api/requirements/intake`
- `optical-spec requirement-intake --text "..." --json`

## Agent Studio Phase 2

Agent Studio now includes a Requirement Intake / 需求输入 workspace for this
preview surface. The workspace accepts English or Chinese requirement text,
defaults to `use_external_llm=false`, and displays extracted constraints,
material references, missing inputs, recommended questions, local RAG context,
draft optical spec fields, confidence, conflicts, safety flags, and raw JSON.

The UI labels these outputs as draft/preview. Local RAG context is grounding
evidence, not a correctness proof. The workspace has no solver execution,
upload, tag, or release controls.

`--use-external-llm` and `use_external_llm=true` are opt-in requests only. They
still do not call a provider unless `OSA_ENABLE_EXTERNAL_LLM=1`, provider
configuration is enabled, and the configured API key environment variable is
present.

## rc9+1 Phase 3a LLM Audit Hardening

Phase 3a makes the opt-in LLM path auditable before any provider call. The
backend builds a prompt bundle with deterministic constraints, selected local
RAG snippets, missing-input questions, and safety flags. The returned prompt
preview is redacted. User material details are excluded from the LLM prompt by
default and are included only when explicitly requested; even then they remain
`user_must_verify=true`.

The `mock_openai_compatible` provider is local and deterministic. It can return
proposed suggestions for tests and fixtures without network access. LLM
suggestions are labelled proposed / not confirmed, and deterministic
constraints remain authoritative when conflicts are detected.

## rc9+1 Phase 3b Manual Live Smoke Preparation

Phase 3b reuses the requirement-intake prompt bundle, redaction, and audit
models to prepare a manual-only Qwen/DashScope live-smoke path. The default
intake flow still does not call an external LLM. The live-smoke gate is not
approved by default, is not part of CI or the readiness suite, and must not be
run by Codex / automation.

The default live-smoke prompt excludes user material details. If a future
maintainer explicitly opts into including user material details, those details
must remain redacted where needed and marked `user_must_verify=true`. Any live
smoke output is provider connectivity / response-format evidence only; it is
not a correctness proof or optical validation result.

## rc9+1 Phase 4 Benchmark Baseline

Phase 4 adds a deterministic local benchmark suite for requirement intake,
user material parsing/merge behavior, missing-input questions, and draft field
coverage. The suite separates safety invariants from quality metrics:
external LLM calls, solver execution, upload, tag/release actions, secret
leakage, and version drift are hard failures, while parser and question-quality
gaps are recorded as warnings / known gaps.

The committed baseline report is
[`../validation/requirement_intake/requirement_intake_benchmark_report.md`](../validation/requirement_intake/requirement_intake_benchmark_report.md).
See [`requirement_intake_benchmarks.md`](requirement_intake_benchmarks.md) for
the evaluator contract and limitations. This benchmark is local quality
evidence only; it is not production validation, not solver validation, and not
an optical correctness proof.

## rc9+1 Phase 4b Warning Reduction

Phase 4b reduces benchmark warnings through deterministic parser and local RAG
improvements only. It adds bilingual material aliases, short-symbol boundary
checks, conservative custom-material mention handling, solver/application
synonyms, richer missing-input questions, and lexical RAG ranking improvements.
Custom material names remain `source=unknown` or user-provided records and
`user_must_verify=true`; they are not silently promoted into builtin material
records.

The delta record is
[`../validation/requirement_intake/requirement_intake_benchmark_delta_2026-05-24.md`](../validation/requirement_intake/requirement_intake_benchmark_delta_2026-05-24.md).
Gaussian beam requests are conservatively mapped into the existing lens /
optics preview path unless a dedicated schema is added later. This is still a
quality baseline, not production validation or an optical correctness proof.

## rc9+1 Phase 5 Requirement Review

Phase 5 adds `POST /api/requirements/review` and
`optical-spec requirement-review --json`. The review step lets users answer
missing-input questions and merge those answers into a draft/review-only
`OpticalSpec` export. It preserves status and provenance for deterministic
fields, local RAG, user materials, user answers, and `llm_proposed` suggestions
when present.

Incomplete drafts keep `validation_preview.warnings` and
`validation_preview.missing_fields`. Unknown answer fields remain in
`unmapped_answers`; deterministic/user conflicts preserve both values and mark
the affected field ambiguous for review. The review workflow does not call an
external LLM, run a solver, upload, or create/modify tags or releases.

## Boundaries

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
- No external solver is run by default.
- No external LLM is called by default.
- No upload, tag, or release action is performed.
