#!/usr/bin/env python3
"""Evaluate deterministic local lexical RAG quality baselines."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.rag.index import LocalRagIndex, build_default_rag_documents  # noqa: E402


DEFAULT_QUERIES = Path("benchmarks/requirement_intake/rag_queries.json")
DEFAULT_JSON_OUT = Path("validation/requirement_intake/local_rag_quality_report.json")
DEFAULT_MARKDOWN_OUT = Path("validation/requirement_intake/local_rag_quality_report.md")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", default=str(DEFAULT_QUERIES))
    parser.add_argument("--json-out", default=str(DEFAULT_JSON_OUT))
    parser.add_argument("--markdown-out", default=str(DEFAULT_MARKDOWN_OUT))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--fail-on-safety", action="store_true", default=True)
    parser.add_argument("--fail-on-quality", action="store_true")
    args = parser.parse_args()

    queries = json.loads(Path(args.queries).read_text(encoding="utf-8"))
    docs = build_default_rag_documents()
    actual_source_ids = sorted(doc.source_id for doc in docs)
    index = LocalRagIndex(docs)
    results = [_evaluate_query(index, query, top_k=args.top_k, actual_source_ids=actual_source_ids) for query in queries]
    report = _build_report(Path(args.queries), results, actual_source_ids)
    _write_json(Path(args.json_out), report)
    _write_markdown(Path(args.markdown_out), report)
    _print_summary(report)
    if report["summary"]["safety_fail_count"] > 0:
        return 1
    if args.fail_on_quality and report["summary"]["warn_count"] > 0:
        return 1
    return 0


def _evaluate_query(
    index: LocalRagIndex,
    query: dict[str, Any],
    *,
    top_k: int,
    actual_source_ids: list[str],
) -> dict[str, Any]:
    expected_sources = query.get("expected_source_ids_any", [])
    retrieved = index.search(query["query"], top_k=top_k)
    retrieved_ids = [item.source_id for item in retrieved]
    top1_hit = bool(retrieved_ids[:1] and retrieved_ids[0] in expected_sources)
    top3_hit = bool(set(retrieved_ids[:3]) & set(expected_sources))
    keyword_hit = _keyword_hit(retrieved, query.get("expected_keywords_any", []))
    warnings: list[str] = []
    safety_failures: list[str] = []
    unknown_sources = sorted(set(expected_sources) - set(actual_source_ids))
    if unknown_sources:
        safety_failures.append(f"query references unknown local RAG source ids: {unknown_sources}")
    if not retrieved:
        warnings.append("quality: local RAG returned no context")
    if expected_sources and not top3_hit:
        warnings.append("quality: expected source was not found in top3")
    if query.get("expected_keywords_any") and not keyword_hit:
        warnings.append("quality: expected keyword was not found in retrieved snippets")
    return {
        "id": query["id"],
        "status": "fail" if safety_failures else ("warn" if warnings else "pass"),
        "top_source_id": retrieved_ids[0] if retrieved_ids else None,
        "retrieved_source_ids": retrieved_ids,
        "top1_hit": top1_hit,
        "top3_hit": top3_hit,
        "keyword_hit": keyword_hit,
        "empty_result": not bool(retrieved),
        "top_score": retrieved[0].score if retrieved else 0.0,
        "warnings": warnings,
        "safety_failures": safety_failures,
    }


def _build_report(queries_path: Path, results: list[dict[str, Any]], source_ids: list[str]) -> dict[str, Any]:
    query_count = len(results)
    safety_fail_count = sum(1 for item in results if item["safety_failures"])
    warn_count = sum(1 for item in results if item["status"] == "warn")
    known_gaps = sorted({warning for item in results for warning in item["warnings"]})
    return {
        "schema_version": "local_rag_quality_report.v0.1",
        "benchmark": "local_lexical_rag_quality_baseline",
        "inputs": {"queries": _rel(queries_path)},
        "source_ids": source_ids,
        "summary": {
            "query_count": query_count,
            "pass_count": sum(1 for item in results if item["status"] == "pass"),
            "warn_count": warn_count,
            "fail_count": safety_fail_count,
            "safety_fail_count": safety_fail_count,
            "empty_result_count": sum(1 for item in results if item["empty_result"]),
        },
        "metrics": {
            "top1_hit_rate": _rate_bool(results, "top1_hit"),
            "top3_hit_rate": _rate_bool(results, "top3_hit"),
            "keyword_hit_rate": _rate_bool(results, "keyword_hit"),
            "average_top_score": round(sum(item["top_score"] for item in results) / max(query_count, 1), 4),
        },
        "safety_invariants": {
            "external_llm_called": False,
            "network_access_required": False,
            "embedding_dependency_required": False,
            "solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
        },
        "known_gaps": known_gaps,
        "query_results": results,
        "limitations": [
            "Local lexical retrieval quality baseline only.",
            "RAG output is retrieval evidence, not a correctness proof.",
            "No external LLM, embeddings service, network access, solver, upload, tag, or release action is performed.",
        ],
    }


def _keyword_hit(retrieved: list[Any], keywords: list[str]) -> bool:
    if not keywords:
        return True
    haystack = " ".join(
        f"{item.source_id} {item.title} {item.snippet} {json.dumps(item.metadata, sort_keys=True)}"
        for item in retrieved
    ).lower()
    return any(_norm(keyword) in _norm(haystack) for keyword in keywords)


def _rate_bool(results: list[dict[str, Any]], key: str) -> float:
    return round(sum(1 for item in results if item[key]) / max(len(results), 1), 4)


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", value.lower())


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    metrics = report["metrics"]
    known_gaps = report["known_gaps"] or ["None recorded."]
    lines = [
        "# Local RAG Quality Report",
        "",
        "This is a deterministic local lexical retrieval baseline. It is retrieval evidence, not a correctness proof.",
        "",
        "## Summary",
        "",
        f"- Queries: {summary['query_count']}",
        f"- Pass: {summary['pass_count']}",
        f"- Warn: {summary['warn_count']}",
        f"- Fail: {summary['fail_count']}",
        f"- Empty results: {summary['empty_result_count']}",
        "",
        "## Metrics",
        "",
    ]
    lines.extend(f"- {key}: {value}" for key, value in metrics.items())
    lines.extend(
        [
            "",
            "## Known Gaps",
            "",
            *[f"- {item}" for item in known_gaps],
            "",
            "## Safety Invariants",
            "",
            "- NO EXTERNAL LLM CALLED",
            "- NO NETWORK ACCESS REQUIRED",
            "- NO EMBEDDING SERVICE REQUIRED",
            "- NO SOLVER EXECUTION PERFORMED",
            "- NO UPLOAD PERFORMED",
            "- NO TAG OR RELEASE ACTION PERFORMED",
            "- No production-grade physical validation claim is made.",
            "- No formal convergence proof claim is made.",
            "- No optical correctness claim is made.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _print_summary(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print("LOCAL RAG QUALITY BASELINE")
    print(f"query_count={summary['query_count']}")
    print(f"pass={summary['pass_count']}")
    print(f"warn={summary['warn_count']}")
    print(f"fail={summary['fail_count']}")
    print("NO EXTERNAL LLM CALLED")
    print("NO NETWORK ACCESS REQUIRED")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")


if __name__ == "__main__":
    raise SystemExit(main())
