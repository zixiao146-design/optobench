"""PyPI publication readiness checklist checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_pypi_publication_readiness_checklist_tracks_current_gate():
    path = ROOT / "docs" / "pypi_publication_readiness_checklist.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")

    assert "TestPyPI uploaded: yes" in text
    assert "TestPyPI version: 0.9.0rc6.dev0" in text
    assert "TestPyPI upload for 0.9.0rc9.dev0: not performed" in text
    assert "Clean install from TestPyPI: passed" in text
    assert "PyPI published: no" in text
    assert "PyPI publication approval: not granted" in text
    assert "Upload command authorized for PyPI: no" in text
    assert "v1.0 public contract freeze: approved" in text
    assert "docs/v1_0_public_contract_freeze_status.md" in text
    assert "Explicit maintainer approval" in text
    assert "Quality gates passed" in text
    assert "GitHub Actions CI passed" in text
    assert "`python -m build` passed" in text
    assert "`python -m twine check dist/*` passed" in text
    assert "Validation claims reviewed and kept conservative" in text
    assert "Do not publish PyPI yet" in text
    assert "Prepare PyPI only after a separate explicit publication decision" in text
    assert "docs/rc9_pypi_publication_decision_review.md" in text
    assert "Current recommendation: keep PyPI deferred" in text
    assert "Upload command authorized for PyPI: no" in text
    assert "docs/v1_0_pypi_gate.md" in text
    assert "PyPI and TestPyPI remain" in text
    assert "no upload command is authorized here" in text
    assert "python scripts/audit_packaging_metadata.py" in text
    assert "python scripts/audit_runtime_environment.py" in text
    assert "python scripts/audit_package_contents.py" in text
    assert "scripts/audit_clean_install_matrix.sh" in text
    assert "docs/dependency_boundary_policy.md" in text
    assert "docs/pypi_metadata_readiness_audit.md" in text
    assert "docs/license_and_attribution_audit.md" in text
    assert "docs/runtime_compatibility_matrix.md" in text
    assert "docs/clean_install_matrix.md" in text
    assert "docs/ci_platform_compatibility_matrix.md" in text
    assert "docs/local_vs_ci_verification_coverage.md" in text
    assert "docs/ci_safety_policy.md" in text
    assert "python scripts/audit_ci_workflows.py" in text
    assert "docs/ci_coverage_decision_matrix.md" in text
    assert "docs/python_version_support_policy.md" in text
    assert "docs/platform_support_policy.md" in text
    assert "docs/ci_matrix_expansion_plan.md" in text
    assert "validation/ci_coverage_status.json" in text
    assert "python scripts/check_ci_coverage_status.py" in text
    assert "Current automatic GitHub Actions coverage is Linux/Python 3.11" in text
    assert "do not expand the CI matrix before a separate" in text
    assert "Package contents audit must run after a local build" in text
    assert "clean install matrix audit must run after a local" in text
    assert "scripts/run_rc9_v1_readiness_suite.sh" in text
    assert "docs/rc9_v1_readiness_suite.md" in text
    assert "docs/rc9_v1_readiness_evidence_index.md" in text
    assert "docs/rc9_v1_go_no_go_review_template.md" in text
    assert "docs/rc9_v1_readiness_suite_review_decision.md" in text
    assert "docs/rc9_v1_go_no_go_current_status.md" in text
    assert "preflight evidence input only" in text
    assert "not sufficient PyPI, TestPyPI, release, tag, or version approval" in text
    assert "no upload command is authorized by the suite" in text


def test_pypi_publication_readiness_checklist_records_risks_and_limits():
    text = (ROOT / "docs" / "pypi_publication_readiness_checklist.md").read_text(
        encoding="utf-8"
    )

    for phrase in [
        "Package name claim is permanent once published",
        "File/version uploads cannot be freely overwritten",
        "Bad metadata may require a new version",
        "PyPI yanking is possible but not the same as deletion",
        "Production claims must remain conservative",
        "Dependency resolution differs from TestPyPI",
        "does not authorize PyPI publication",
        "formal convergence proof claims",
        "TestPyPI upload for `0.9.0rc9.dev0`: not performed",
    ]:
        assert phrase in text
