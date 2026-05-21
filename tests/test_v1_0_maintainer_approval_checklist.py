"""v1.0 maintainer approval checklist checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_maintainer_approval_checklist_lists_release_approval_items():
    path = ROOT / "docs" / "v1_0_maintainer_approval_checklist.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "Approve the `v1.0.0` release goal",
        "Approve final version switch to `1.0.0`",
        "Approve final release notes",
        "Approve `v1.0.0` tag creation",
        "Approve GitHub release creation",
        "Confirm final verification passed",
    ]:
        assert phrase in text


def test_v1_0_maintainer_approval_checklist_keeps_publication_and_claims_separate():
    text = (ROOT / "docs" / "v1_0_maintainer_approval_checklist.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "Decide PyPI separately",
        "Decide TestPyPI separately",
        "Confirm no token is printed, committed, logged, or pasted into chat",
        "Confirm no production-grade validation claim is made",
        "Confirm no formal convergence proof claim is made",
        "Confirm Elmer deferred status is acceptable",
        "Confirm the public contract freeze remains valid",
        "Confirm default paths do not execute external solvers",
    ]:
        assert phrase in text
