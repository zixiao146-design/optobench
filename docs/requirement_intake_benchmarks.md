# Requirement Intake Benchmarks

The requirement intake benchmark suite is a deterministic local quality
baseline for rc9+1 requirement intake. It evaluates draft extraction,
missing-input questions, user material library handling, and safety invariants
without external LLM calls, live smoke, solver execution, uploads, tags, or
release actions.

This benchmark is quality evidence only. It is not production validation, not
solver validation, not a formal convergence proof, and not an optical
correctness proof. It is also not an optical correctness proof for any
generated draft spec field.

## Inputs

- `benchmarks/requirement_intake/cases.json` contains English and Chinese
  natural-language requirement cases.
- `benchmarks/requirement_intake/user_material_cases.json` contains JSON, CSV,
  and pasted-text user material cases, including builtin conflict checks.

Every user material record must remain `user_must_verify=true`. User material
records are preview/design-assist data and are not a production material
database.

## Run

```bash
python3.11 scripts/evaluate_requirement_intake_benchmarks.py
```

The default reports are:

- `validation/requirement_intake/requirement_intake_benchmark_report.json`
- `validation/requirement_intake/requirement_intake_benchmark_report.md`

Temporary review runs can use:

```bash
python3.11 scripts/evaluate_requirement_intake_benchmarks.py \
  --json-out /tmp/requirement_intake_benchmark_report.json \
  --markdown-out /tmp/requirement_intake_benchmark_report.md
```

## Scoring

Safety invariant failures are hard failures:

- external LLM call;
- Qwen/DashScope live smoke execution;
- external solver execution;
- upload;
- tag or release action;
- secret-looking value recorded;
- package version drift.

Quality misses are baseline warnings in the initial baseline:

- missed material, wavelength, application, or solver hint;
- missed missing-input question keyword;
- empty local RAG context;
- user material parsing or merge quality gap.

Committed reports may contain `warnings` and `known_gaps`. Those warnings are
intentional baseline evidence and must not be rewritten as pass.

## rc9+1 Phase 4b Warning Reduction

Phase 4b reduces the initial 20 requirement-intake warnings through actual
deterministic parser/RAG improvements rather than expectation relaxation. The
current committed report records 64 pass, 0 warn, 0 fail, and 0 safety
failures. The delta report is
`validation/requirement_intake/requirement_intake_benchmark_delta_2026-05-24.md`.

Changes include bilingual material aliases, short-symbol false-positive
guards, conservative custom material mentions that remain `user_must_verify`,
solver/application synonym coverage, missing-question improvements, and local
lexical RAG ranking improvements. Future quality warnings should remain
visible as warnings / known gaps unless the underlying deterministic behavior
is actually improved.

## Boundaries

- No external LLM is called.
- No Qwen/DashScope live smoke is run.
- No solver is executed.
- No upload is performed.
- No tag or release action is performed.
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
