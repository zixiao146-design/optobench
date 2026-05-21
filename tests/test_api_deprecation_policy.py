"""API deprecation policy checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_api_deprecation_policy_docs_exist_and_classify_deprecation_rules():
    combined = ""
    for rel in ["docs/api_deprecation_policy.md", "docs/api_deprecation_policy.zh-CN.md"]:
        path = ROOT / rel
        assert path.exists()
        combined += " ".join(path.read_text(encoding="utf-8").split())
    for phrase in [
        "Preview endpoints",
        "may change or be removed",
        "Candidate-stable endpoints",
        "migration note",
        "Frozen endpoints",
        "breaking-change policy",
        "no silent removal of frozen surface",
        "Governance and evidence endpoints",
        "maintainer-facing",
    ]:
        assert phrase in combined
