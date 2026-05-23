from optical_spec_agent.rag import (
    LocalRagIndex,
    RagDocument,
    build_default_rag_documents,
    build_rag_from_texts,
)


def test_local_rag_search_returns_explainable_context():
    index = LocalRagIndex(
        [
            RagDocument(
                source_id="doc-waveguide",
                title="Waveguide note",
                text="Silicon waveguide designs often use SiO2 as a cladding at 1550 nm.",
                metadata={"kind": "note"},
            )
        ]
    )

    results = index.search("Si waveguide SiO2", top_k=3)

    assert results
    assert results[0].source_id == "doc-waveguide"
    assert results[0].snippet
    assert results[0].score > 0
    assert results[0].provenance.startswith("local_lexical_overlap:")


def test_default_rag_documents_include_policy_and_material_context():
    docs = build_default_rag_documents()
    source_ids = {doc.source_id for doc in docs}

    assert "preview-boundary" in source_ids
    assert any(source_id.startswith("material:") for source_id in source_ids)


def test_build_rag_from_texts_is_local_only():
    docs = build_rag_from_texts({"local-note": "RAG grounding is local lexical evidence."})
    index = LocalRagIndex(docs)

    results = index.search("local lexical evidence")

    assert results[0].source_id == "local-note"
    assert "correctness" not in results[0].provenance.lower()
