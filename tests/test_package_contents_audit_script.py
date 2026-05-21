"""Package contents audit script checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_audit(env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "scripts/audit_package_contents.py"],
        cwd=ROOT,
        env=merged_env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )


def test_package_contents_audit_script_runs_after_build(tmp_path):
    build = subprocess.run(
        [sys.executable, "-m", "build"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=240,
        check=False,
    )
    assert build.returncode == 0, build.stdout + build.stderr

    result = _run_audit()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PACKAGE CONTENTS AUDIT PASSED" in result.stdout
    assert "NO UPLOAD PERFORMED" in result.stdout

    report_path = tmp_path / "package-contents.json"
    result = _run_audit({"OSA_PACKAGE_CONTENTS_REPORT": str(report_path)})
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert report["expected_version"] == "0.9.0rc9.dev0"
    assert report["wheel"]["entry_points_include_optical_spec"] is True
    assert report["wheel"]["forbidden_members"] == []
    assert report["sdist"]["forbidden_members"] == []


def test_package_contents_audit_script_has_no_publish_or_release_commands():
    text = (ROOT / "scripts" / "audit_package_contents.py").read_text(encoding="utf-8")
    forbidden = [
        "twine upload",
        "python -m twine upload",
        "gh release create",
        "git push",
        "git tag",
        "OSA_RUN_OPTIONAL_",
    ]
    for phrase in forbidden:
        assert phrase not in text

