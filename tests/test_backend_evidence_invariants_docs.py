"""Backend evidence invariant documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_backend_evidence_invariants_docs_exist_and_cover_rc9_state():
    for name in [
        "backend_evidence_invariants.md",
        "backend_evidence_invariants.zh-CN.md",
    ]:
        path = ROOT / "docs" / name
        assert path.exists()
        text = path.read_text(encoding="utf-8")
        for phrase in [
            "v0.9.0rc8",
            "0.9.0rc9.dev0",
            "v0.9.0rc9",
            "v1.0.0",
            "PyPI",
            "TestPyPI",
            "Gmsh",
            "Optiland",
            "Meep",
            "MPB",
            "Elmer",
        ]:
            assert phrase in text


def test_backend_evidence_invariants_docs_record_no_side_effect_boundaries():
    text = (ROOT / "docs" / "backend_evidence_invariants.md").read_text(
        encoding="utf-8"
    )
    for phrase in [
        "Default gates do not execute solvers",
        "No production-grade physical validation is claimed",
        "No production-grade solver validation is claimed",
        "No formal convergence proof is claimed",
        "No optical correctness claim is made",
        "No tag creation is approved",
        "No GitHub release creation is approved",
        "NO SOLVER EXECUTION PERFORMED",
        "NO UPLOAD PERFORMED",
        "NO TAG CREATED",
        "NO RELEASE CREATED",
        "scripts/check_api_surface_classification.py",
        "every `/api/*`",
    ]:
        assert phrase in text
