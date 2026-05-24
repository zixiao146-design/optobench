# Local RAG Quality Report

This is a deterministic local lexical retrieval baseline. It is retrieval evidence, not a correctness proof.

## Summary

- Queries: 26
- Pass: 25
- Warn: 1
- Fail: 0
- Empty results: 0

## Metrics

- top1_hit_rate: 0.9615
- top3_hit_rate: 0.9615
- keyword_hit_rate: 1.0
- average_top_score: 0.9351

## Known Gaps

- quality: expected source was not found in top3

## Safety Invariants

- NO EXTERNAL LLM CALLED
- NO NETWORK ACCESS REQUIRED
- NO EMBEDDING SERVICE REQUIRED
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG OR RELEASE ACTION PERFORMED
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
