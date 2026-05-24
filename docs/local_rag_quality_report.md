# Local RAG Quality Report

The local RAG quality report is a deterministic baseline for the lexical
grounding layer used by requirement intake. It measures whether the in-memory
`LocalRagIndex` returns expected local sources and snippets for a fixed query
set.

This report is retrieval quality evidence only. It is not a correctness proof,
not production validation, not solver validation, and not optical correctness
evidence.

## Inputs

- `benchmarks/requirement_intake/rag_queries.json`
- Current default local RAG documents from `build_default_rag_documents()`

The query set uses actual source IDs from the current local index:

- `preview-boundary`
- `requirement-intake`
- `external-llm-policy`
- `material:ag`
- `material:air`
- `material:al2o3`
- `material:au`
- `material:gaas`
- `material:glass_bk7_preview`
- `material:glass_fused_silica_preview`
- `material:ito`
- `material:si`
- `material:si3n4`
- `material:sio2`
- `material:tio2`
- `material:water`

## Run

```bash
python3.11 scripts/evaluate_local_rag_quality.py
```

The default reports are:

- `validation/requirement_intake/local_rag_quality_report.json`
- `validation/requirement_intake/local_rag_quality_report.md`

Temporary review runs can use:

```bash
python3.11 scripts/evaluate_local_rag_quality.py \
  --json-out /tmp/local_rag_quality_report.json \
  --markdown-out /tmp/local_rag_quality_report.md
```

## Metrics

- `top1_hit_rate`
- `top3_hit_rate`
- `keyword_hit_rate`
- `empty_result_count`
- `average_top_score`

Warnings and `known_gaps` are retained as baseline evidence. They should not be
converted into pass status unless the underlying retrieval quality improves.

## rc9+1 Phase 4b Warning Reduction

Phase 4b reduces the initial local RAG warning by improving deterministic
lexical source ranking and bilingual grounding terms. The current committed
report records 26 pass, 0 warn, 0 fail, and 0 safety failures.

The RAG layer remains lexical-only and deterministic. It does not use
embeddings, vector databases, network calls, external LLM calls, or LLM
reranking, and its results remain retrieval evidence rather than a correctness
proof.

## Boundaries

- Local lexical retrieval only.
- No embeddings service is required.
- No network access is required.
- No external LLM is called.
- No solver is executed.
- No upload is performed.
- No tag or release action is performed.
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
