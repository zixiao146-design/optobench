# Requirement Review Workflow

rc9+1 Phase 5 adds a local, review-only step after requirement intake. Users can
answer missing-input questions, merge those answers with deterministic intake
fields, and inspect a draft `OpticalSpec` JSON export.

This workflow is not a solver run, not production validation, and not an optical
correctness proof. It does not call external LLM providers, does not upload
files, and does not create or modify tags or releases.

## Scope

- Input: a `RequirementIntakeResult` from `POST /api/requirements/intake` or
  `optical-spec requirement-intake --json`.
- Input: user answers with `question_id`, `field_name`, `value`, `status`, and
  optional `unit` / `note`.
- Output: a `RequirementReviewResult` with merged constraints, applied answers,
  unmapped answers, conflicts, provenance, validation-preview warnings, safety
  flags, and a draft `OpticalSpec`.
- API: `POST /api/requirements/review`.
- CLI: `optical-spec requirement-review --intake-file intake.json
  --answers-file answers.json --json`.

## Merge Policy

Deterministic confirmed fields are never silently overwritten. If a user answer
disagrees with an existing deterministic value, both values are preserved, the
affected field is marked `ambiguous`, and the conflict must be reviewed.

Unknown `field_name` values are not forced into the `OpticalSpec` schema. They
remain in `applied_answers`, `unmapped_answers`, and provenance metadata with
warnings so reviewers can decide how to handle them.

## Validation Preview

The review service may run the existing safe `SpecValidator` preview, but it
does not fabricate geometry, simulation, material, or output fields to make a
draft pass validation. Incomplete drafts keep `validation_preview.warnings` and
`validation_preview.missing_fields`.

`validation_preview.production_ready=false` and
`validation_preview.solver_ready=false` remain explicit until a separate review
and validation process proves otherwise.

## Safety Flags

Every review result records:

- `external_llm_called` inherited from the intake result.
- `new_external_llm_call_performed=false`.
- `external_solver_executed=false`.
- `upload_performed=false`.
- `tag_or_release_action_performed=false`.
- `production_grade_validation_claimed=false`.
- `formal_convergence_proof_claimed=false`.
- `optical_correctness_claimed=false`.

## Agent Studio

Agent Studio renders missing-question answer forms, draft JSON preview,
provenance, conflicts, unmapped-answer warnings, and guarded preview handoff
actions. Copy/download JSON controls are browser-side user actions only; they do
not write into the repository or backend by default.

Validate, adapter-preview, and workflow-plan actions remain preview-only. If the
draft is incomplete or incompatible, Agent Studio shows warnings instead of
forcing preview generation.

## Handoff Compatibility Matrix

rc9+1 Phase 5b adds
`docs/requirement_review_handoff_matrix.md` and
`validation/requirement_review/requirement_review_handoff_matrix.md` to record
how representative draft exports behave when they enter validate,
adapter-preview, and workflow-plan preview paths.

The matrix keeps `ok`, `warn`, `blocked`, and `not_applicable` states separate.
`not_applicable` means a path was intentionally not attempted and is not counted
as a warning or failure. Blocked and warning paths are valid preview evidence;
they are not rewritten as pass. The evaluator does not run solvers, call
external LLMs, upload, or create tag/release actions.

rc9+1 Phase 5c adds `src/optical_spec_agent/requirements/handoff.py` to keep
handoff diagnostics reusable. The helper structures existing draft values for
preview adapters, records workflow-plan input as `draft_review_result`, and
keeps incomplete drafts as `needs_review` with visible blockers.

rc9+1 Phase 5d exposes the helper diagnostics as API `handoff_readiness` and
renders them in Agent Studio. Backend readiness is the source of truth for the
UI. Agent Studio shows `ok`, `warn`, `blocked`, and `not_applicable` separately,
displays missing fields and blocker reasons, and keeps preview actions manual.
Fixture mode may display stored readiness but does not auto-run validate,
adapter-preview, or workflow-plan.
