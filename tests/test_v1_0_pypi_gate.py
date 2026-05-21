"""v1.0 PyPI gate checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_v1_0_pypi_gate_records_current_status_and_options():
    path = ROOT / "docs" / "v1_0_pypi_gate.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    for phrase in [
        "PyPI published: no",
        "PyPI publication approval: not granted",
        "TestPyPI status: only 0.9.0rc6.dev0 verified",
        "Continue GitHub-only distribution",
        "Publish latest release candidate to TestPyPI only",
        "Publish a pre-release to PyPI",
        "Publish PyPI only after `v1.0.0` approval",
    ]:
        assert phrase in text


def test_v1_0_pypi_gate_keeps_publication_deferred_and_boundaries_clear():
    text = (ROOT / "docs" / "v1_0_pypi_gate.md").read_text(encoding="utf-8")

    for phrase in [
        "I approve PyPI publication for optical-spec-agent version <version>.",
        "Keep PyPI deferred",
        "No TestPyPI upload and no PyPI upload are authorized",
        "PyPI publication does not imply production-grade validation",
        "PyPI publication does not imply formal convergence proof or optical",
        "docs/v1_0_planning_review_decision.md",
        "PyPI publication approval\nis not granted",
        "docs/rc9_next_track_decision.md",
        "PyPI and TestPyPI not\nselected",
        "docs/dependency_boundary_policy.md",
        "docs/pypi_metadata_readiness_audit.md",
        "docs/license_and_attribution_audit.md",
        "python scripts/audit_packaging_metadata.py",
        "python scripts/audit_runtime_environment.py",
        "python scripts/audit_package_contents.py",
        "scripts/audit_clean_install_matrix.sh",
        "does not imply solver availability",
        "docs/runtime_compatibility_matrix.md",
        "docs/clean_install_matrix.md",
        "docs/ci_platform_compatibility_matrix.md",
        "docs/local_vs_ci_verification_coverage.md",
        "docs/ci_safety_policy.md",
        "python scripts/audit_ci_workflows.py",
        "Automatic CI coverage is Linux/Python 3.11",
    ]:
        assert phrase in text
