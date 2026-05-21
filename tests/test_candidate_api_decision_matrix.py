"""Candidate API decision matrix checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_candidate_api_decision_matrix_docs_exist_and_cover_buckets():
    combined = ""
    for rel in [
        "docs/candidate_api_decision_matrix.md",
        "docs/candidate_api_decision_matrix.zh-CN.md",
    ]:
        path = ROOT / rel
        assert path.exists(), rel
        combined += path.read_text(encoding="utf-8")
    for phrase in [
        "candidate-stable",
        "preview",
        "maintainer-governance",
        "frozen",
        "non-contract",
        "Local Agent API core endpoints",
        "backend evidence summary",
        "material/domain/calculator preview surfaces",
        "optical-language diagnostics",
        "optional solver governance surfaces",
        "API contract version `0.1`",
        "future promotion candidate",
        "not promoted now",
    ]:
        assert phrase in combined


def test_candidate_api_decision_matrix_keeps_surfaces_in_current_buckets():
    text = (ROOT / "docs" / "candidate_api_decision_matrix.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "remain frozen",
        "remain candidate-stable",
        "remain preview",
        "remain governance",
        "remain non-contract",
        "future promotion candidate",
        "/api/backend-evidence-summary",
        "/api/application-domain-benchmarks",
        "/api/optical-language/infer",
        "PyPI publication does not imply promotion",
    ]:
        assert phrase in text

