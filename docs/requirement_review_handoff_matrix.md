# Requirement Review Handoff Matrix

rc9+1 Phase 5b adds deterministic local compatibility evidence for draft
`OpticalSpec` exports produced by the requirement review workflow. The matrix
answers whether representative review-only drafts can enter validate preview,
adapter-preview scaffold generation, and workflow-plan preview paths.
rc9+1 Phase 5c adds warning/blocker triage and low-risk draft-to-preview bridge
diagnostics; it does not change the draft/review-only boundary.

This is preview compatibility evidence only. It is not production validation,
not solver-ready proof, and not an optical correctness proof. The evaluator
does not call external LLM providers, does not run Qwen/DashScope live smoke,
does not run solvers, does not upload, and does not create or modify tags or GitHub releases.

## Scope

- Cases: `benchmarks/requirement_review/handoff_cases.json`
- Evaluator: `scripts/evaluate_requirement_review_handoff.py`
- JSON report:
  `validation/requirement_review/requirement_review_handoff_matrix.json`
- Markdown report:
  `validation/requirement_review/requirement_review_handoff_matrix.md`
- Phase 5c delta:
  `validation/requirement_review/requirement_review_handoff_delta_2026-05-24.md`

Each case starts from natural-language requirement intake, applies user review
answers, exports a draft `OpticalSpec`, then observes safe handoff paths:

- validate preview: existing `SpecValidator` diagnostics through the review
  result.
- adapter-preview: scaffold-only `adapter.generate(...)` with no solver
  execution.
- workflow-plan: transparent draft-summary input derived from the review
  result, preserving missing fields, conflicts, and unmapped answers.

## Status Values

- `ok`: the path accepted the draft without additional handoff warnings.
- `warn`: the path returned preview evidence with warnings or missing fields.
- `blocked`: the path was intentionally blocked, unsupported, or incompatible.
- `not_applicable`: the path was intentionally not attempted and is not counted
  as a warning or failure.
- `error`: an unexpected exception or allowed-status mismatch occurred.

`not_applicable` means the handoff path was intentionally skipped for that
case; it is not counted as a warning or failure.

Handoff warnings and blocked preview paths are valid evidence. They must not be
rewritten as pass. Safety violations and unexpected exceptions are the only hard
failures.

## Safety Invariants

The evaluator hard-fails if it observes any of these conditions:

- No external LLM call may be performed.
- No solver execution or optional solver opt-in may be performed.
- No upload may be performed.
- No tag or release action may be performed.
- No production-grade validation may be claimed.
- No formal convergence proof may be claimed.
- No optical correctness claim may be made.
- No secret-looking API key value may appear in report payloads.

`not_applicable` handoff paths are not safety failures, warnings, or quality
failures. They record that a case intentionally skipped a path.

## Running The Matrix

```bash
python3.11 scripts/evaluate_requirement_review_handoff.py \
  --json-out validation/requirement_review/requirement_review_handoff_matrix.json \
  --markdown-out validation/requirement_review/requirement_review_handoff_matrix.md \
  --fail-on-safety \
  --fail-on-unexpected-error
```

The report is deterministic: it has no timestamps, absolute paths, machine
names, random ordering, raw secrets, external network calls, or live LLM output.

## Current Interpretation

The matrix preserves draft/review-only language. Incomplete draft specs may
still enter validate preview and workflow-plan preview with warnings; adapter
preview may be `ok`, `warn`, `blocked`, or `not_applicable` depending on the
case and adapter. Unsupported adapter requests are expected to block cleanly.

Phase 5c routes validation, adapter-preview, and workflow-plan diagnostics
through `src/optical_spec_agent/requirements/handoff.py`. That helper only maps
already-present draft fields into preview-friendly summaries. It does not fill
fake geometry, material, simulation, or output values. Workflow-plan input is
recorded as `draft_review_result` and includes missing fields rather than
hiding them.

Phase 5d uses the same backend readiness metadata in Agent Studio. The frontend
treats API `handoff_readiness` as the source of truth, displays
`not_applicable` neutrally, and keeps preview buttons as manual guarded actions.
The UI does not auto-run validate, adapter-preview, or workflow-plan in demo
mode.

Known gaps are retained in the committed report. They are compatibility
evidence for future review mapping work, not production validation blockers.
