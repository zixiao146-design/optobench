"""rc9 to v1.0 release sequence checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_rc9_to_v1_0_release_sequence_lists_possible_sequence():
    path = ROOT / "docs" / "rc9_to_v1_0_release_sequence.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Continue `0.9.0rc9.dev0` readiness/backend engineering",
        "Decide whether an rc9 release draft is needed",
        "prepare a `v0.9.0rc9` release draft",
        "Tag/release rc9 only after explicit maintainer approval",
        "Decide the PyPI path separately",
        "Prepare a `v1.0.0` release draft only after approval",
        "Tag/release `v1.0.0` only after explicit approval",
        "Publish PyPI only after separate explicit approval",
    ]:
        assert phrase in text


def test_rc9_to_v1_0_release_sequence_blocks_automatic_transitions():
    text = (ROOT / "docs" / "rc9_to_v1_0_release_sequence.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "No automatic transition from rc9 to `v1.0.0`",
        "No automatic PyPI publication",
        "No automatic TestPyPI upload",
        "No production-grade validation claim is made",
        "No formal convergence proof claim is made",
    ]:
        assert phrase in text
