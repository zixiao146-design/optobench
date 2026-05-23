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

The endpoint and CLI command are local-only. They do not call external LLMs,
run solvers, upload packages, create tags, or create releases.

## Boundaries

- RAG retrieval is local grounding, not a correctness proof.
- No production-grade physical validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
