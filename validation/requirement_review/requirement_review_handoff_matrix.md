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
- Adapter preview: 3 ok / 3 warn / 1 blocked / 6 not_applicable
- Workflow plan: 6 ok / 5 warn / 0 blocked / 2 not_applicable

## Status Counts

- Case status counts: {'warn': 13}
- Validate status counts: {'warn': 13}
- Adapter preview status counts: {'blocked': 1, 'not_applicable': 6, 'ok': 3, 'warn': 3}
- Workflow plan status counts: {'not_applicable': 2, 'ok': 6, 'warn': 5}

## Blockers By Frequency

- validation_preview:missing_fields: 13
- validation_preview:errors: 10
- review:unanswered_questions: 7
- workflow_plan:input_has_unanswered_questions: 5
- workflow_plan:adapter_unresolved: 2
- adapter_preview:missing_required:geometry_material.geometry_definition.lens_surface_sequence: 1
- adapter_preview:missing_required:geometry_material.material_system.glass_catalog: 1
- adapter_preview:missing_required:simulation.source_setting.fields: 1
- adapter_preview:unsupported_adapter: 1
- review:unmapped_answers: 1

## Known Gaps

- Adapter-preview compatibility varies by adapter and draft completeness; blocked preview paths are expected evidence when cases allow them.
- Some draft exports remain needs_review because Phase 5 does not fabricate missing geometry, simulation, material, or output fields.
- Workflow-plan input is a transparent draft summary and preserves missing fields instead of hiding them.
- adapter_preview:missing_required:geometry_material.geometry_definition.lens_surface_sequence
- adapter_preview:missing_required:geometry_material.material_system.glass_catalog
- adapter_preview:missing_required:simulation.source_setting.fields
- adapter_preview:unsupported_adapter
- review:unanswered_questions
- review:unmapped_answers
- validation_preview:errors
- validation_preview:missing_fields
- workflow_plan:adapter_unresolved
- workflow_plan:input_has_unanswered_questions

## Cases

| Case | Draft | Validate | Adapter | Workflow | Expected blockers | Unexpected blockers |
| --- | --- | --- | --- | --- | --- | --- |
| waveguide_complete_minimal | needs_review | warn | ok | ok | validation_preview:missing_fields | none |
| waveguide_incomplete_missing_geometry | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, review:unanswered_questions, workflow_plan:input_has_unanswered_questions | none |
| thin_film_ar_complete_minimal | needs_review | warn | not_applicable | ok | validation_preview:missing_fields, validation_preview:errors | none |
| thin_film_missing_layer_thickness | needs_review | warn | not_applicable | not_applicable | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions | none |
| plasmonics_meep_scaffold_preview | needs_review | warn | warn | ok | validation_preview:missing_fields | none |
| photonic_crystal_mpb_preview | needs_review | warn | ok | ok | validation_preview:missing_fields, validation_preview:errors | none |
| gmsh_mesh_preview | needs_review | warn | ok | ok | validation_preview:missing_fields, validation_preview:errors | none |
| optiland_lens_preview | needs_review | warn | warn | ok | validation_preview:missing_fields, validation_preview:errors, adapter_preview:missing_required:geometry_material.geometry_definition.lens_surface_sequence, adapter_preview:missing_required:geometry_material.material_system.glass_catalog, adapter_preview:missing_required:simulation.source_setting.fields | none |
| fiber_coupling_review | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions, workflow_plan:input_has_unanswered_questions | none |
| polarization_jones_review | needs_review | warn | not_applicable | warn | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions, workflow_plan:adapter_unresolved, workflow_plan:input_has_unanswered_questions | none |
| custom_material_review | needs_review | warn | warn | warn | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions, workflow_plan:input_has_unanswered_questions | none |
| ambiguous_underconstrained_review | needs_review | warn | not_applicable | not_applicable | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions, review:unmapped_answers | none |
| unsupported_adapter_blocked | needs_review | warn | blocked | warn | validation_preview:missing_fields, validation_preview:errors, review:unanswered_questions, adapter_preview:unsupported_adapter, workflow_plan:adapter_unresolved, workflow_plan:input_has_unanswered_questions | none |

## Safety Boundary

- No solver execution was performed.
- No external LLM call was performed.
- No upload was performed.
- No tag or release action was performed.
- No production validation is claimed.
- No optical correctness proof is claimed.
