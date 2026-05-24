"""Small local lexical retrieval index for preview grounding."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Mapping

from pydantic import BaseModel, Field

from optical_spec_agent.materials.catalog import list_materials


KNOWN_PHRASES: tuple[str, ...] = (
    "光纤耦合",
    "光栅耦合器",
    "模式重叠",
    "波导",
    "偏振",
    "波片",
    "等离激元",
    "纳米颗粒",
    "纳米天线",
    "超表面",
    "超透镜",
    "光子晶体",
    "光线追迹",
    "高斯光束",
    "熔融石英",
    "二氧化硅",
    "氮化硅",
    "氧化铝",
    "氧化铟锡",
    "砷化镓",
    "材料预览",
    "用户需验证",
    "本地依据",
    "正确性证明",
    "生产级验证",
)

SOURCE_PRIORITY: dict[str, int] = {
    "preview-boundary": 0,
    "requirement-intake": 1,
    "external-llm-policy": 2,
    "material:si": 10,
    "material:sio2": 11,
    "material:au": 12,
    "material:ag": 13,
    "material:air": 14,
    "material:water": 15,
}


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
        results.sort(key=lambda item: (-item.score, SOURCE_PRIORITY.get(item.source_id, 100), item.source_id))
        return results[:top_k]


def build_default_rag_documents() -> list[RagDocument]:
    docs = [
        RagDocument(
            source_id="preview-boundary",
            title="Preview boundary policy",
            text=(
                "optical-spec-agent provides local design-assist previews. "
                "RAG grounding, calculators, and generated solver scaffolds are not "
                "production-grade physical validation, formal convergence proof, or optical correctness. "
                "Material preview values are not a trusted material database and must be verified by the user "
                "before measurement, fabrication, or physical conclusions. "
                "本地预览不是生产级验证、形式化收敛证明或光学正确性证明；材料预览值需要用户自行验证。"
            ),
            metadata={"kind": "policy"},
        ),
        RagDocument(
            source_id="requirement-intake",
            title="Requirement intake preview",
            text=(
                "Requirement intake extracts draft constraints, materials, solver hints, "
                "missing inputs, and review questions from optical design text. "
                "It recognizes preview domains such as waveguides, thin films, AR coatings, "
                "fiber coupling, grating couplers, Jones polarization, plasmonics, nanoparticles, "
                "metasurfaces, metalenses, photonic crystals, Gaussian beam focus, and lens ray tracing. "
                "需求输入会提取草案约束、材料、求解器提示和缺失问题，覆盖波导、薄膜、增透膜、"
                "光纤耦合、光栅耦合器、偏振、等离激元、纳米颗粒、超表面、超透镜、光子晶体、"
                "高斯光束和透镜光线追迹等本地预览场景。"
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
    phrases = [_phrase_token(phrase) for phrase in KNOWN_PHRASES if phrase.lower() in lowered]
    return latin + cjk + phrases


def _phrase_token(phrase: str) -> str:
    return re.sub(r"\s+", "_", phrase.lower())


def _snippet(text: str, query_tokens: Counter[str]) -> str:
    if not text:
        return ""
    lowered = text.lower()
    positions = [lowered.find(token) for token in query_tokens if token and lowered.find(token) >= 0]
    start = max(min(positions) - 60, 0) if positions else 0
    end = min(start + 220, len(text))
    snippet = text[start:end].strip()
    return snippet or text[:220].strip()
