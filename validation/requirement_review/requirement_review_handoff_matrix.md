# Draft OpticalSpec Handoff Compatibility Matrix

This is rc9+1 Phase 5b preview compatibility evidence for review-only draft `OpticalSpec` exports.

- Boundary: Preview compatibility evidence only: no solver execution, no external LLM call, no upload, no tag/release action, no production validation, and no optical correctness proof.
- Handoff warnings and blocked preview paths are valid evidence when expected by the case.
- `not_applicable` means the path was intentionally not attempted and is not counted as a warning or failure.

## Summary

- Cases: 13
- Pass: 0
- Warn: 13
- Fail: 0
- Safety failures: 0
- Unexpected errors: 0
- Validate preview: 0 ok / 13 warn
- Adapter preview: 2 ok / 4 warn / 1 blocked / 6 not_applicable
- Workflow plan: 3 ok / 8 warn / 0 blocked / 2 not_applicable

## Blockers By Frequency

- validation_preview:missing_fields: 13
- review:unanswered_questions: 10
- validation_preview:errors: 10
- workflow_plan:input_has_unanswered_questions: 8
- adapter_preview:not_applicable: 6
- adapter_preview:missing_required: 3
- workflow_plan:adapter_unresolved: 3
- workflow_plan:not_applicable: 2
- adapter_preview:unsupported_adapter: 1
- review:unmapped_answers: 1

## Known Gaps

- Adapter-preview compatibility varies by adapter and draft completeness; blocked preview paths are expected evidence when cases allow them.
- Some draft exports remain needs_review because Phase 5 does not fabricate missing geometry, simulation, material, or output fields.
- Workflow-plan input is a transparent draft summary and preserves missing fields instead of hiding them.
- adapter_preview:missing_required
- adapter_preview:not_applicable
- adapter_preview:unsupported_adapter
- review:unmapped_answers
- validation_preview:missing_fields
- workflow_plan:adapter_unresolved
- workflow_plan:not_applicable

## Cases

| Case | Draft | Validate | Adapter | Workflow | Expected blockers | Unexpected blockers |
| --- | --- | --- | --- | --- | --- | --- |
| waveguide_complete_minimal | needs_review | warn | ok | ok | validation_preview:missing_fields | none |
| waveguide_incomplete_missing_geometry | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, adapter_preview:not_applicable | review:unanswered_questions, workflow_plan:input_has_unanswered_questions |
| thin_film_ar_complete_minimal | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, adapter_preview:not_applicable | validation_preview:errors, review:unanswered_questions, workflow_plan:adapter_unresolved, workflow_plan:input_has_unanswered_questions |
| thin_film_missing_layer_thickness | needs_review | warn | not_applicable | not_applicable | validation_preview:missing_fields, adapter_preview:not_applicable, workflow_plan:not_applicable | validation_preview:errors, review:unanswered_questions |
| plasmonics_meep_scaffold_preview | needs_review | warn | warn | warn | validation_preview:missing_fields | review:unanswered_questions, workflow_plan:input_has_unanswered_questions |
| photonic_crystal_mpb_preview | needs_review | warn | ok | ok | validation_preview:missing_fields | validation_preview:errors |
| gmsh_mesh_preview | needs_review | warn | warn | warn | validation_preview:missing_fields | validation_preview:errors, review:unanswered_questions, adapter_preview:missing_required, workflow_plan:input_has_unanswered_questions |
| optiland_lens_preview | needs_review | warn | warn | ok | validation_preview:missing_fields, adapter_preview:missing_required | validation_preview:errors |
| fiber_coupling_review | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, adapter_preview:not_applicable | validation_preview:errors, review:unanswered_questions, workflow_plan:input_has_unanswered_questions |
| polarization_jones_review | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, adapter_preview:not_applicable | validation_preview:errors, review:unanswered_questions, workflow_plan:adapter_unresolved, workflow_plan:input_has_unanswered_questions |
| custom_material_review | needs_review | warn | warn | warn | validation_preview:missing_fields | validation_preview:errors, review:unanswered_questions, adapter_preview:missing_required, workflow_plan:input_has_unanswered_questions |
| ambiguous_underconstrained_review | needs_review | warn | not_applicable | not_applicable | validation_preview:missing_fields, review:unmapped_answers, adapter_preview:not_applicable, workflow_plan:not_applicable | validation_preview:errors, review:unanswered_questions |
| unsupported_adapter_blocked | needs_review | warn | blocked | warn | validation_preview:missing_fields, adapter_preview:unsupported_adapter, workflow_plan:adapter_unresolved | validation_preview:errors, review:unanswered_questions, workflow_plan:input_has_unanswered_questions |

## Safety Boundary

- No solver execution was performed.
- No external LLM call was performed.
- No upload was performed.
- No tag or release action was performed.
- No production validation is claimed.
- No optical correctness proof is claimed.
