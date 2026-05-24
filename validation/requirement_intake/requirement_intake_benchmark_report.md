# Requirement Intake Benchmark Report

This is a deterministic local quality baseline. It is not production validation, not a solver validation, and not an optical correctness proof.

## Summary

- Cases: 64
- Pass: 44
- Warn: 20
- Fail: 0
- Safety failures: 0

## Metrics

- material_match_rate: 0.9038
- wavelength_match_rate: 1.0
- application_hint_match_rate: 0.7308
- solver_hint_match_rate: 0.2692
- missing_input_question_hit_rate: 1.0
- rag_context_available_rate: 0.7692
- no_external_llm_call_rate: 1.0
- no_solver_execution_rate: 1.0
- user_material_valid_case_rate: 0.9167
- user_material_must_verify_rate: 1.0

## Known Gaps

- quality: expected application candidate was not detected
- quality: expected local RAG context was empty
- quality: expected material was not detected

## Safety Invariants

- NO EXTERNAL LLM CALLED
- NO LIVE SMOKE EXECUTED
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG OR RELEASE ACTION PERFORMED
- NO SECRET VALUE RECORDED
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
