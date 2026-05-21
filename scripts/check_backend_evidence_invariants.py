#!/usr/bin/env python3
"""Check rc9 backend evidence invariants without external side effects.

This checker is intentionally local-only. It does not execute solvers, call
external LLMs, upload packages, create tags, or create releases.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.examples.domain_benchmarks import (  # noqa: E402
    evaluate_all_domain_scenarios,
)


EXPECTED_VERSION = "0.9.0rc9.dev0"
CURRENT_PUBLIC_PRERELEASE = "v0.9.0rc8"
EXPECTED_TESTPYPI_VERSION = "0.9.0rc6.dev0"
SOLVER_EXPECTATIONS = {
    "gmsh": {
        "review_status": "accepted_as_optional_manual_mesh_generation_smoke_evidence",
        "evidence": "validation/gmsh/gmsh_micro_benchmark_2026-05-20.md",
    },
    "optiland": {
        "review_status": "accepted_as_optional_manual_ray_path_smoke_evidence",
        "evidence": "validation/optiland/optiland_micro_benchmark_2026-05-20.md",
    },
    "meep": {
        "review_status": "accepted_as_optional_manual_pymeep_fdtd_smoke_evidence",
        "evidence": "validation/meep/meep_micro_benchmark_2026-05-20.md",
    },
    "mpb": {
        "review_status": "accepted_as_optional_manual_mpb_band_structure_smoke_evidence",
        "evidence": "validation/mpb/mpb_micro_benchmark_2026-05-20.md",
    },
}


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _load_json(path: str) -> Any:
    return json.loads(_read(path))


def _package_version() -> str:
    return tomllib.loads(_read("pyproject.toml"))["project"]["version"]


def _init_version() -> str:
    text = _read("src/optical_spec_agent/__init__.py")
    match = re.search(r"__version__\s*=\s*[\"']([^\"']+)[\"']", text)
    if not match:
        raise AssertionError("__version__ not found")
    return match.group(1)


def _require(condition: bool, message: str, findings: list[str]) -> None:
    if not condition:
        findings.append(message)


def _require_phrases(path: str, phrases: list[str], findings: list[str]) -> None:
    text = _read(path)
    for phrase in phrases:
        _require(phrase in text, f"{path} missing phrase: {phrase}", findings)


def _check_version_and_release_state(findings: list[str]) -> dict[str, Any]:
    pyproject_version = _package_version()
    init_version = _init_version()
    _require(pyproject_version == EXPECTED_VERSION, "pyproject version drifted", findings)
    _require(init_version == EXPECTED_VERSION, "__version__ drifted", findings)

    _require_phrases(
        "docs/release_readiness_current.md",
        [
            "Current public prerelease: `v0.9.0rc8`",
            "Current main development version: `0.9.0rc9.dev0`",
            "`v0.9.0rc9` tag has not been created",
            "`v1.0.0` tag has not been created",
            "PyPI published: no",
            "TestPyPI uploaded: yes, for `0.9.0rc6.dev0`",
            "TestPyPI upload for `0.9.0rc9.dev0`: not performed",
            "PyPI publication approval: not granted",
        ],
        findings,
    )
    _require_phrases(
        "docs/rc9_next_track_decision.md",
        [
            "Current public prerelease remains v0.9.0rc8",
            "Current main development version remains 0.9.0rc9.dev0",
            "v0.9.0rc9 tag has not been created",
            "v1.0.0 tag has not been created",
            "No TestPyPI upload is approved",
            "No PyPI publication is approved",
        ],
        findings,
    )
    public_contract = _load_json("docs/public_contract_manifest.json")
    release_state = public_contract["release_state"]
    _require(public_contract["version_scope"] == EXPECTED_VERSION, "public contract version drifted", findings)
    _require(
        public_contract["current_public_prerelease"] == CURRENT_PUBLIC_PRERELEASE,
        "current public prerelease drifted",
        findings,
    )
    _require(release_state["v0_9_0rc9_tag_created"] is False, "rc9 tag claimed as created", findings)
    _require(release_state["v1_0_0_released"] is False, "v1.0.0 claimed as released", findings)
    _require(release_state["pypi_published"] is False, "PyPI claimed as published", findings)
    _require(
        release_state["testpypi_uploaded_version"] == EXPECTED_TESTPYPI_VERSION,
        "TestPyPI verified version drifted",
        findings,
    )
    _require(
        release_state["testpypi_upload_for_0_9_0rc9_dev0_performed"] is False,
        "rc9.dev0 TestPyPI upload claimed as performed",
        findings,
    )
    return {
        "pyproject_version": pyproject_version,
        "init_version": init_version,
        "current_public_prerelease": CURRENT_PUBLIC_PRERELEASE,
        "testpypi_verified_version": release_state["testpypi_uploaded_version"],
    }


def _check_solver_evidence_state(findings: list[str]) -> dict[str, Any]:
    manifest = _load_json("validation/solver_validation_micro_benchmarks.json")
    _require(manifest["default_runs_solver"] is False, "solver manifest defaults to execution", findings)
    _require(manifest["opt_in_required"] is True, "solver manifest lost opt-in requirement", findings)
    _require(
        manifest["solver_evidence_closed_for"] == ["gmsh", "optiland", "meep", "mpb"],
        "solver closed-loop list drifted",
        findings,
    )
    _require(manifest["solver_evidence_deferred_for"] == ["elmer"], "solver deferred list drifted", findings)
    _require(
        manifest["production_grade_validation_claimed"] is False,
        "solver manifest overclaims production-grade validation",
        findings,
    )
    _require(
        manifest["formal_convergence_proof_claimed"] is False,
        "solver manifest overclaims formal convergence proof",
        findings,
    )

    solvers = {entry["solver_name"]: entry for entry in manifest["solvers"]}
    for solver, expected in SOLVER_EXPECTATIONS.items():
        entry = solvers.get(solver)
        _require(entry is not None, f"{solver} missing from solver manifest", findings)
        if entry is None:
            continue
        _require(entry["approval_status"] == "approved_executed", f"{solver} approval status drifted", findings)
        _require(entry["execution_authorized"] is False, f"{solver} future execution became authorized", findings)
        _require(entry["last_execution_status"] == "passed", f"{solver} execution status drifted", findings)
        _require(entry["review_status"] == expected["review_status"], f"{solver} review status drifted", findings)
        _require(entry["last_execution_evidence"] == expected["evidence"], f"{solver} evidence path drifted", findings)
        _require(entry["default_runs_solver"] is False, f"{solver} default execution changed", findings)
        _require(entry["no_further_solver_authorized"] is True, f"{solver} future solver authorization drifted", findings)
        _require((ROOT / expected["evidence"]).exists(), f"{solver} evidence file missing", findings)
        _require((ROOT / entry["review_record_path"]).exists(), f"{solver} review record missing", findings)

    elmer = solvers.get("elmer")
    _require(elmer is not None, "elmer missing from solver manifest", findings)
    if elmer is not None:
        _require(elmer["approval_status"] == "deferred", "Elmer approval status drifted", findings)
        _require(elmer["execution_authorized"] is False, "Elmer execution became authorized", findings)
        _require(elmer["last_execution_status"] == "not_run", "Elmer execution status drifted", findings)
        _require("Level 2" in elmer["current_maturity"], "Elmer maturity no longer Level 2/deferred", findings)
        _require("Level 3" not in elmer["current_maturity"], "Elmer was marked Level 3", findings)

    _require_phrases(
        "docs/optional_solver_evidence_summary.md",
        [
            "Gmsh | candidate ready through CLI/PATH profile",
            "Optiland | candidate ready through local Python/package profile",
            "Meep | candidate ready through `OSA_SOLVER_PYTHON` profile",
            "MPB | candidate ready through `OSA_SOLVER_PYTHON` and `meep.mpb`",
            "Elmer | deferred until maintainable install route exists",
            "no solver execution by default",
            "No production-grade physical validation is claimed.",
            "No formal convergence proof is claimed.",
            "No optical correctness claim is made.",
        ],
        findings,
    )
    return {
        "closed_for": manifest["solver_evidence_closed_for"],
        "deferred_for": manifest["solver_evidence_deferred_for"],
        "default_runs_solver": manifest["default_runs_solver"],
    }


def _check_boundary_state(findings: list[str]) -> dict[str, bool]:
    boundary_docs = [
        "docs/preview_boundary_policy.md",
        "docs/backend_validation_maturity_matrix.md",
        "docs/optional_solver_evidence_summary.md",
        "docs/v1_0_planning_review_decision.md",
    ]
    for path in boundary_docs:
        _require((ROOT / path).exists(), f"{path} missing", findings)
    _require_phrases(
        "docs/preview_boundary_policy.md",
        [
            "No production-grade physical validation",
            "No formal convergence proof",
            "No optical correctness claim",
        ],
        findings,
    )
    _require_phrases(
        "docs/v1_0_planning_review_decision.md",
        [
            "No production-grade validation claim is made",
            "No formal convergence proof claim is made",
            "No optical correctness claim is made",
        ],
        findings,
    )
    return {
        "production_grade_physical_validation_claimed": False,
        "production_grade_solver_validation_claimed": False,
        "formal_convergence_proof_claimed": False,
        "optical_correctness_claimed": False,
    }


def _check_benchmark_and_fixture_state(findings: list[str]) -> dict[str, Any]:
    benchmark_payload = evaluate_all_domain_scenarios().model_dump(mode="json")
    summary = benchmark_payload["summary"]
    _require(summary["total"] == 19, "application benchmark total drifted", findings)
    _require(summary["pass"] == 19, "application benchmark pass count drifted", findings)
    _require(summary["warn"] == 0, "application benchmark warn count drifted", findings)
    _require(summary["fail"] == 0, "application benchmark fail count drifted", findings)

    api_manifest = _load_json("examples/api/frontend_fixture_manifest.json")
    _require(api_manifest["current_public_prerelease"] == CURRENT_PUBLIC_PRERELEASE, "API fixture prerelease drifted", findings)
    _require(
        api_manifest["current_main_development_version"] == EXPECTED_VERSION,
        "API fixture main version drifted",
        findings,
    )
    _require(len(api_manifest["fixtures"]) >= 40, "API fixture manifest unexpectedly small", findings)
    for entry in api_manifest["fixtures"]:
        for flag in [
            "no_network",
            "external_solver_executed",
            "external_llm_required",
            "production_grade_validation_claimed",
            "formal_convergence_proof_claimed",
            "proprietary_solver_required",
        ]:
            expected = True if flag == "no_network" else False
            _require(entry[flag] is expected, f"API fixture {entry['name']} changed {flag}", findings)

    for path in [
        "docs/backend_validation_maturity_matrix.md",
        "docs/preview_boundary_policy.md",
        "examples/api/frontend_fixture_manifest.json",
        "docs/public_contract_manifest.json",
    ]:
        _require((ROOT / path).exists(), f"{path} missing", findings)

    return {
        "application_domain_benchmarks": {
            "pass": summary["pass"],
            "warn": summary["warn"],
            "fail": summary["fail"],
            "total": summary["total"],
        },
        "api_fixture_count": len(api_manifest["fixtures"]),
    }


def _check_publication_state(findings: list[str]) -> dict[str, bool]:
    _require_phrases(
        "docs/testpypi_upload_approval_v0.9.0rc9.dev0.md",
        [
            "TestPyPI upload approval: pending",
            "PyPI publication approval: not granted",
            "Upload command authorized: no",
            "TestPyPI upload for 0.9.0rc9.dev0: not performed",
            "DO NOT RUN WITHOUT APPROVAL",
        ],
        findings,
    )
    _require_phrases(
        "docs/pypi_publication_decision.md",
        [
            "PyPI published: no",
            "PyPI publication approval: not granted",
            "Do not publish automatically",
        ],
        findings,
    )
    _require_phrases(
        "docs/rc9_next_track_decision.md",
        [
            "not selected: rc9 release draft",
            "not selected: TestPyPI",
            "not selected: PyPI",
            "not selected: tag/release",
        ],
        findings,
    )
    return {
        "pypi_publication_approved": False,
        "testpypi_upload_authorized_for_rc9_dev0": False,
        "tag_release_approved": False,
    }


def build_report() -> dict[str, Any]:
    findings: list[str] = []
    report = {
        "schema_version": "backend_evidence_invariants.v0.1",
        "local_only": True,
        "external_solver_executed": False,
        "external_llm_called": False,
        "upload_performed": False,
        "tag_created": False,
        "release_created": False,
        "version_release_state": _check_version_and_release_state(findings),
        "solver_evidence_state": _check_solver_evidence_state(findings),
        "boundary_state": _check_boundary_state(findings),
        "benchmark_and_fixture_state": _check_benchmark_and_fixture_state(findings),
        "publication_state": _check_publication_state(findings),
        "findings": findings,
    }
    report["passed"] = not findings
    return report


def main() -> int:
    report = build_report()
    report_path = os.environ.get("OSA_BACKEND_INVARIANTS_REPORT")
    if report_path:
        Path(report_path).write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    if not report["passed"]:
        print("BACKEND EVIDENCE INVARIANTS FAILED")
        for finding in report["findings"]:
            print(f"- {finding}")
        return 1

    print("BACKEND EVIDENCE INVARIANTS PASSED")
    print("NO SOLVER EXECUTION PERFORMED")
    print("NO EXTERNAL LLM CALLED")
    print("NO UPLOAD PERFORMED")
    print("NO TAG CREATED")
    print("NO RELEASE CREATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
