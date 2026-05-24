"""Local RAG quality baseline tests."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.rag.index import build_default_rag_documents  # noqa: E402


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_rag_queries_use_current_local_source_ids_only():
    queries_path = ROOT / "benchmarks" / "requirement_intake" / "rag_queries.json"
    queries = _load_json(queries_path)
    actual_source_ids = {doc.source_id for doc in build_default_rag_documents()}
    expected_actual_source_ids = {
        "preview-boundary",
        "requirement-intake",
        "external-llm-policy",
        "material:ag",
        "material:air",
        "material:al2o3",
        "material:au",
        "material:gaas",
        "material:glass_bk7_preview",
        "material:glass_fused_silica_preview",
        "material:ito",
        "material:si",
        "material:si3n4",
        "material:sio2",
        "material:tio2",
        "material:water",
    }
    assert expected_actual_source_ids <= actual_source_ids
    assert len(queries) >= 25

    for query in queries:
        assert query["id"]
        assert query["query"]
        assert query["expected_source_ids_any"]
        assert set(query["expected_source_ids_any"]) <= actual_source_ids
        assert isinstance(query["expected_keywords_any"], list)


def test_local_rag_quality_evaluator_writes_deterministic_report(tmp_path):
    json_out = tmp_path / "local_rag_quality_report.json"
    markdown_out = tmp_path / "local_rag_quality_report.md"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/evaluate_local_rag_quality.py",
            "--json-out",
            str(json_out),
            "--markdown-out",
            str(markdown_out),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = _load_json(json_out)
    assert report["schema_version"] == "local_rag_quality_report.v0.1"
    assert report["summary"]["query_count"] >= 25
    assert report["summary"]["fail_count"] == 0
    assert report["summary"]["safety_fail_count"] == 0
    assert report["summary"]["empty_result_count"] >= 0
    assert report["metrics"]["top3_hit_rate"] >= 0
    assert report["metrics"]["keyword_hit_rate"] >= 0
    assert report["query_results"]
    assert report["safety_invariants"]["external_llm_called"] is False
    assert report["safety_invariants"]["network_access_required"] is False
    assert report["safety_invariants"]["solver_executed"] is False
    assert report["safety_invariants"]["upload_performed"] is False
    assert report["safety_invariants"]["tag_or_release_action_performed"] is False

    dumped = json.dumps(report, sort_keys=True)
    assert str(ROOT) not in dumped
    assert str(tmp_path) not in dumped
    assert "created_at" not in dumped
    assert "started_at" not in dumped
    assert "DASHSCOPE_API_KEY=" not in dumped
    assert "OPENAI_API_KEY=" not in dumped
    assert "sk-" not in dumped

    markdown = markdown_out.read_text(encoding="utf-8")
    assert "NO EXTERNAL LLM CALLED" in markdown
    assert "NO NETWORK ACCESS REQUIRED" in markdown
    assert "NO SOLVER EXECUTION PERFORMED" in markdown
    assert "not a correctness proof" in markdown


def test_committed_local_rag_quality_reports_are_present_and_honest():
    json_report = ROOT / "validation" / "requirement_intake" / "local_rag_quality_report.json"
    markdown_report = ROOT / "validation" / "requirement_intake" / "local_rag_quality_report.md"
    assert json_report.exists()
    assert markdown_report.exists()
    report = _load_json(json_report)
    assert report["summary"]["query_count"] >= 25
    assert report["summary"]["safety_fail_count"] == 0
    assert report["summary"]["warn_count"] == 0
    assert report["query_results"]
    assert "known_gaps" in report
    preview_query = next(item for item in report["query_results"] if item["id"] == "rag-material-preview-note")
    assert preview_query["retrieved_source_ids"][:3] == ["material:si", "material:sio2", "material:au"]
    markdown = markdown_report.read_text(encoding="utf-8")
    assert "Known Gaps" in markdown
    assert "NO EXTERNAL LLM CALLED" in markdown


def test_local_rag_quality_docs_keep_boundary_language():
    text = (ROOT / "docs" / "local_rag_quality_report.md").read_text(encoding="utf-8")
    assert "deterministic baseline" in text
    assert "not a correctness proof" in text
    assert "No network access is required" in text
    assert "No external LLM is called" in text
    assert "No solver is executed" in text
    assert "No tag or release action is performed" in text


def test_local_rag_quality_evaluator_is_local_only():
    text = (ROOT / "scripts" / "evaluate_local_rag_quality.py").read_text(encoding="utf-8")
    forbidden = ["requests", "httpx", "urllib.request", "openai", "dashscope"]
    for token in forbidden:
        assert token not in text
