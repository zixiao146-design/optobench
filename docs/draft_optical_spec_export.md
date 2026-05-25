# Draft OpticalSpec Export

The draft `OpticalSpec` export is a review artifact. It captures deterministic
requirement-intake fields, user answers, local RAG provenance, user-material
references, and proposed LLM metadata when present. It is not a
production-ready simulation specification.

## What The Export Contains

- `task`, `physics`, `geometry_material`, `simulation`, and `output` sections
  using the existing `OpticalSpec` status-field structure where possible.
- `_draft_metadata` with draft ID, review status, provenance, conflicts,
  unmapped answers, safety flags, and review-only markers.
- Field status values such as `confirmed`, `inferred`, `user_provided`,
  `user_confirmed`, `ambiguous`, or `missing`.
- Provenance sources including deterministic intake, deterministic keywords,
  local RAG, user answers, user materials, and `llm_proposed` suggestions.

## What The Export Does Not Do

- It does not fill fake geometry, simulation, material, or output values just
  to satisfy validation.
- It does not mark LLM suggestions as confirmed.
- It does not run solvers.
- It does not call Qwen/DashScope or any external LLM provider.
- It does not upload to TestPyPI/PyPI.
- It does not create, move, delete, or push tags.
- It does not create or modify GitHub Releases.
- It does not claim production-grade physical validation, formal convergence
  proof, or optical correctness.

## Incomplete Drafts

Incomplete drafts are expected in Phase 5. The review response keeps
`draft_status=needs_review`, includes validation-preview warnings and missing
fields, and recommends reviewing unanswered inputs before adapter or workflow
preview handoff.

Adapter-preview and workflow-plan handoff are guarded preview actions. If a
draft is incomplete or incompatible, callers should show the warnings and keep
the draft in review rather than forcing generation.

rc9+1 Phase 5b tracks these guarded handoffs in
`validation/requirement_review/requirement_review_handoff_matrix.md`. The
matrix distinguishes preview paths that are `ok`, `warn`, `blocked`, or
`not_applicable`; `not_applicable` means the path was intentionally skipped and
is not counted as a warning or failure.

rc9+1 Phase 5c improves the bridge diagnostics used by that matrix. Existing
draft values can be normalized into adapter-preview request shapes, but missing
geometry, material, simulation, or output fields are still left missing and
reported as blockers or warnings. Workflow-plan text is derived from
`draft_review_result` and keeps the missing-field list visible.

rc9+1 Phase 5d adds `handoff_readiness` metadata to the review API response and
Agent Studio review panel. It is preview guidance only: not solver execution,
not production validation, and not an optical correctness proof. Disabled
preview buttons show blocker reasons and next actions from the backend
readiness payload.

## Example Surfaces

- Request fixture: `examples/api/requirement_review_request.json`
- Response fixture: `examples/api/requirement_review_response.json`
- API endpoint: `POST /api/requirements/review`
- CLI command: `optical-spec requirement-review --intake-file intake.json
  --answers-file answers.json --json`
