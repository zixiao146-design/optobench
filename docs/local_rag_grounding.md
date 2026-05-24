# Local RAG Grounding

Local RAG grounding is a preview lexical retrieval layer for requirement
intake. It uses local documents and material summaries only. It does not use a
vector database, embeddings, external network calls, or an external LLM.

## Retrieval Mode

The first implementation uses token overlap and keyword scoring. It returns:

- `source_id`
- `title`
- `snippet`
- `score`
- `provenance`
- metadata

Scores are explainable lexical overlap hints. They are not proof of factual
correctness, physical accuracy, convergence, or optical correctness.

## Data Sources

The default local index is intentionally small and fast. It contains local
policy and design-assist summaries for requirement intake, materials, solver
hints, and preview boundaries. User material records can also be converted into
RAG documents for local grounding.

## API and CLI

- `POST /api/rag/search`
- `optical-spec rag-search --query "..." --json`

## Agent Studio Phase 2

Agent Studio exposes a local RAG search panel inside Requirement Intake. It
accepts a query and `top_k`, calls `POST /api/rag/search`, and displays
`source_id`, title, snippet, score, provenance, and metadata. It is a local
lexical retrieval view only; it does not call an external LLM or access the
network.

The endpoint and CLI command are local-only. They do not call external LLMs,
run solvers, upload packages, create tags, or create releases.

## rc9+1 Phase 4 Quality Baseline

Phase 4 adds a deterministic local RAG quality report over a fixed query set
whose expected source IDs are drawn from the current `LocalRagIndex` source
IDs. The evaluator records top-1/top-3 source hits, keyword hits, empty
results, and average top score. Unknown source IDs are safety failures; source
or keyword misses are quality warnings / known gaps.

The committed report is
[`../validation/requirement_intake/local_rag_quality_report.md`](../validation/requirement_intake/local_rag_quality_report.md).
See [`local_rag_quality_report.md`](local_rag_quality_report.md) for the
report contract. The report is retrieval quality evidence only; it is not a
correctness proof and does not call an external LLM, network service, embedding
service, or solver.

## rc9+1 Phase 4b RAG Warning Reduction

Phase 4b adds bilingual lexical grounding terms, material aliases, and stable
source ranking so the committed local RAG quality report now has 26 pass, 0
warn, 0 fail, and 0 safety failures. This is still local lexical retrieval
only; no embeddings, vector database, network call, external LLM call, or LLM
reranking is introduced.

## Boundaries

- RAG retrieval is local grounding, not a correctness proof.
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
