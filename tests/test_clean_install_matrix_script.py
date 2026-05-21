"""Clean install matrix script checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_clean_install_matrix_script_exists_and_documents_expected_markers():
    path = ROOT / "scripts" / "audit_clean_install_matrix.sh"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "set -euo pipefail" in text
    assert "OSA_CLEAN_INSTALL_BASE" in text
    assert "python3.11" in text
    assert "0.9.0rc9.dev0" in text
    assert "CLEAN INSTALL MATRIX PASSED" in text
    assert "WHEEL INSTALL SMOKE PASSED" in text
    assert "SDIST INSTALL SMOKE PASSED" in text
    assert "NO SOLVER EXECUTION PERFORMED" in text
    assert "NO FRONTEND INSTALL PERFORMED" in text
    assert "NO UPLOAD PERFORMED" in text
    assert "NO TAG CREATED" in text
    assert "NO RELEASE CREATED" in text


def test_clean_install_matrix_script_has_no_publish_tag_release_or_solver_opt_in():
    text = (ROOT / "scripts" / "audit_clean_install_matrix.sh").read_text(encoding="utf-8")
    forbidden = [
        "twine upload",
        "python -m twine upload",
        "gh release create",
        "git tag",
        "OSA_RUN_OPTIONAL_",
    ]
    for phrase in forbidden:
        assert phrase not in text
