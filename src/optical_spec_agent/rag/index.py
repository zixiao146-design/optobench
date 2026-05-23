"""Small local lexical retrieval index for preview grounding."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Mapping

from pydantic import BaseModel, Field

from optical_spec_agent.materials.catalog import list_materials


class RagDocument(BaseModel):
    source_id: str
    title: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedContext(BaseModel):
    source_id: str
    title: str
    snippet: str
    score: float
    provenance: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class LocalRagIndex:
    """In-memory token-overlap retriever.

    It is intentionally simple, deterministic, and local-only. Scores are
    lexical evidence hints, not correctness guarantees.
    """

    def __init__(self, documents: list[RagDocument] | None = None) -> None:
        self._documents: list[RagDocument] = []
        self._tokens: dict[str, Counter[str]] = {}
        if documents:
            self.add_documents(documents)

    def add_document(self, doc: RagDocument) -> None:
        self._documents.append(doc)
        self._tokens[doc.source_id] = Counter(_tokens(f"{doc.title} {doc.text}"))

    def add_documents(self, docs: list[RagDocument]) -> None:
        for doc in docs:
            self.add_document(doc)

    def search(self, query: str, top_k: int = 5) -> list[RetrievedContext]:
        query_tokens = Counter(_tokens(query))
        if not query_tokens or top_k <= 0:
            return []
        results: list[RetrievedContext] = []
        for doc in self._documents:
            doc_tokens = self._tokens.get(doc.source_id, Counter())
            overlap = sum(min(count, doc_tokens.get(token, 0)) for token, count in query_tokens.items())
            if overlap <= 0:
                continue
            score = overlap / max(sum(query_tokens.values()), 1)
            results.append(
                RetrievedContext(
                    source_id=doc.source_id,
                    title=doc.title,
                    snippet=_snippet(doc.text, query_tokens),
                    score=round(float(score), 4),
                    provenance=f"local_lexical_overlap:{doc.source_id}",
                    metadata=doc.metadata,
                )
            )
        results.sort(key=lambda item: (-item.score, item.source_id))
        return results[:top_k]


def build_default_rag_documents() -> list[RagDocument]:
    docs = [
        RagDocument(
            source_id="preview-boundary",
            title="Preview boundary policy",
            text=(
                "optical-spec-agent provides local design-assist previews. "
                "RAG grounding, calculators, and generated solver scaffolds are not "
                "production-grade physical validation, formal convergence proof, or optical correctness."
            ),
            metadata={"kind": "policy"},
        ),
        RagDocument(
            source_id="requirement-intake",
            title="Requirement intake preview",
            text=(
                "Requirement intake extracts draft constraints, materials, solver hints, "
                "missing inputs, and review questions from optical design text."
            ),
            metadata={"kind": "feature"},
        ),
        RagDocument(
            source_id="external-llm-policy",
            title="External LLM policy",
            text=(
                "External LLM providers are disabled by default and require explicit opt-in. "
                "API keys are read only from environment variables and are never returned."
            ),
            metadata={"kind": "policy"},
        ),
    ]
    docs.extend(build_rag_from_material_records([item.model_dump() for item in list_materials()]))
    return docs


def build_rag_from_material_records(records: list[Any]) -> list[RagDocument]:
    docs: list[RagDocument] = []
    for index, record in enumerate(records):
        payload = record.model_dump() if hasattr(record, "model_dump") else dict(record)
        name = payload.get("material_id") or payload.get("name") or payload.get("display_name") or f"material-{index}"
        title = payload.get("display_name") or payload.get("name") or str(name)
        text = " ".join(
            str(value)
            for value in [
                payload.get("display_name"),
                payload.get("name"),
                " ".join(payload.get("aliases", []) or []),
                payload.get("category"),
                payload.get("optical_role"),
                " ".join(payload.get("common_use", []) or []),
                payload.get("source_note"),
            ]
            if value
        )
        docs.append(
            RagDocument(
                source_id=f"material:{name}",
                title=str(title),
                text=text or str(title),
                metadata={"kind": "material", "user_must_verify": True},
            )
        )
    return docs


def build_rag_from_texts(mapping: Mapping[str, str]) -> list[RagDocument]:
    return [
        RagDocument(source_id=str(source_id), title=str(source_id), text=text, metadata={"kind": "text"})
        for source_id, text in mapping.items()
    ]


def _tokens(text: str) -> list[str]:
    lowered = text.lower()
    latin = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)?", lowered)
    cjk = re.findall(r"[\u4e00-\u9fff]", lowered)
    return latin + cjk


def _snippet(text: str, query_tokens: Counter[str]) -> str:
    if not text:
        return ""
    lowered = text.lower()
    positions = [lowered.find(token) for token in query_tokens if token and lowered.find(token) >= 0]
    start = max(min(positions) - 60, 0) if positions else 0
    end = min(start + 220, len(text))
    snippet = text[start:end].strip()
    return snippet or text[:220].strip()
