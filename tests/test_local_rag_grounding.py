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


def test_default_rag_handles_bilingual_requirement_query():
    index = LocalRagIndex(build_default_rag_documents())

    results = index.search("做1550nm光纤耦合到硅波导的需求输入", top_k=5)
    source_ids = {item.source_id for item in results}

    assert results
    assert "requirement-intake" in source_ids
    assert any(source_id in source_ids for source_id in {"material:si", "material:sio2"})


def test_default_rag_previous_material_preview_warning_query_has_expected_source():
    index = LocalRagIndex(build_default_rag_documents())

    results = index.search("trusted material database measurement physical conclusions preview value", top_k=3)

    assert [item.source_id for item in results] == ["material:si", "material:sio2", "material:au"]
    assert all(item.provenance.startswith("local_lexical_overlap:") for item in results)
