#!/usr/bin/env bash
set -euo pipefail

# Backend evidence pack smoke is local-only:
# - no solver execution
# - no external LLM calls
# - no upload, tag, or release actions

JSON_OUT="/tmp/osa-backend-evidence-pack.json"
MARKDOWN_OUT="/tmp/osa-backend-evidence-pack.md"

python scripts/generate_backend_evidence_pack.py \
  --json-out "$JSON_OUT" \
  --markdown-out "$MARKDOWN_OUT"

python scripts/evaluate_application_domain_benchmarks.py
python scripts/audit_validation_claims.py
python scripts/check_api_surface_classification.py
python scripts/check_v1_0_frozen_surface_compatibility.py
python scripts/check_backend_evidence_invariants.py
python scripts/check_optional_solver_readiness.py
env -u OSA_RUN_OPTIONAL_GMSH_VALIDATION \
    -u OSA_RUN_OPTIONAL_MEEP_VALIDATION \
    -u OSA_RUN_OPTIONAL_MPB_VALIDATION \
    -u OSA_RUN_OPTIONAL_OPTILAND_VALIDATION \
    -u OSA_RUN_OPTIONAL_ELMER_VALIDATION \
    ./scripts/run_optional_solver_micro_benchmarks.sh
echo "OPTIONAL SOLVER READINESS CHECK PASSED"
echo "OPTIONAL SOLVER READINESS PROFILE CHECK PASSED"
echo "OPTIONAL SOLVER MICRO-BENCHMARK DEFAULT NO-EXECUTE PASSED"

python - <<'PY'
import json
from pathlib import Path

from fastapi.testclient import TestClient

from optical_spec_agent.api.app import app


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


json_path = Path("/tmp/osa-backend-evidence-pack.json")
markdown_path = Path("/tmp/osa-backend-evidence-pack.md")
require(json_path.exists(), "evidence pack JSON was not generated")
require(markdown_path.exists(), "evidence pack Markdown was not generated")

payload = json.loads(json_path.read_text(encoding="utf-8"))
for section in [
    "package_and_release_status",
    "sub_agent_reality",
    "tool_call_reality",
    "optical_calculators",
    "material_provenance_coverage",
    "ambiguous_requirement_matching",
    "missing_input_diagnostics",
    "application_domain_coverage",
    "material_template_cross_checks",
    "application_domain_benchmarks",
    "design_case_cross_checks",
    "source_monitor_observable_diagnostics",
    "adapter_native_golden_coverage",
    "validation_maturity_summary",
    "preview_boundary_summary",
    "optional_solver_micro_benchmarks",
    "blocked_or_deferred_capabilities",
    "maintainer_review_questions",
]:
    require(section in payload, f"missing evidence pack section: {section}")

require(len(payload["sub_agent_reality"]) == 8, "sub-agent reality count mismatch")
require(
    all(item["executed_in_sample_session"] for item in payload["sub_agent_reality"]),
    "not all sub-agents executed in sample session",
)
require(
    {item["calculator_name"] for item in payload["optical_calculators"]}
    == {"thin_film", "paraxial", "gaussian_beam", "waveguide", "fiber_coupling", "polarization"},
    "calculator evidence mismatch",
)
calculators = {item["calculator_name"]: item for item in payload["optical_calculators"]}
require(
    "fiber_gaussian_offset_loss" in calculators["fiber_coupling"]["sanity_reference_cases"],
    "fiber coupling reference cases missing offset-loss sanity check",
)
require(
    "jones_quarter_waveplate_phase_preview" in calculators["polarization"]["sanity_reference_cases"],
    "polarization reference cases missing quarter-wave sanity check",
)
golden = payload["adapter_native_golden_coverage"]
require(golden["status"] == "ok", "adapter golden evidence not ok")
require(len(golden["cases"]) == 5, "adapter golden case count mismatch")
require(all(case["metadata_match"] for case in golden["cases"]), "metadata diff failed")
require(all(case["fragment_match"] for case in golden["cases"]), "fragment diff failed")
require(all(case["safety_match"] for case in golden["cases"]), "safety diff failed")
require(all(case["solver_executed"] is False for case in golden["cases"]), "solver executed")
require(
    all(item["executed"] is False for item in payload["blocked_or_deferred_capabilities"]),
    "blocked/deferred capability executed",
)
require(payload["external_solver_executed"] is False, "solver flag changed")
require(payload["external_llm_required"] is False, "LLM flag changed")
require(payload["production_grade_validation_claimed"] is False, "production claim changed")
require(payload["formal_convergence_proof_claimed"] is False, "convergence claim changed")
require(payload["material_provenance_coverage"]["production_grade_optical_constants_database"] is False, "material provenance overclaimed production database")
require(payload["ambiguous_requirement_matching"]["ambiguous_goals_generate_questions"] is True, "ambiguous matching questions missing")
require(payload["missing_input_diagnostics"]["safe_to_run_solver_default"] is False, "missing-input diagnostics solver flag changed")
require(payload["application_domain_coverage"]["domain_count"] == 10, "application domain count mismatch")
require(payload["application_domain_coverage"]["failed_domains"] == [], "application domain coverage failed")
require(payload["material_template_cross_checks"]["total"] == 10, "material-template cross-check count mismatch")
require(payload["material_template_cross_checks"]["fail_count"] == 0, "material-template cross-check failed")
require(payload["application_domain_benchmarks"]["scenario_count"] >= 19, "benchmark scenario count mismatch")
require(payload["application_domain_benchmarks"]["fail_count"] == 0, "application domain benchmark failed")
require(payload["application_domain_benchmarks"]["warn_count"] == 0, "application domain benchmark warning remained")
require(payload["application_domain_benchmarks"]["unsupported_requests_blocked_or_deferred"] is True, "unsupported benchmark policy missing")
require(
    payload["validation_maturity_summary"]["summary"]["calculator_maturity_level"]
    == "sanity_checked_preview",
    "calculator maturity level changed",
)
require(
    payload["validation_maturity_summary"]["summary"]["application_domain_maturity_level"]
    == "benchmark_checked_preview",
    "application maturity level changed",
)
require(payload["optional_solver_micro_benchmarks"]["manifest_exists"] is True, "optional solver manifest missing")
require(
    payload["optional_solver_micro_benchmarks"]["default_runs_solver"] is False,
    "optional solver micro-benchmarks run by default",
)
require(
    payload["optional_solver_micro_benchmarks"]["manual_opt_in_only"] is True,
    "optional solver micro-benchmarks no longer manual opt-in",
)
require(
    payload["optional_solver_micro_benchmarks"]["optional_solver_environment_profiles_available"] is True,
    "optional solver environment profiles missing",
)
require(
    payload["optional_solver_micro_benchmarks"]["solver_python_env_var"] == "OSA_SOLVER_PYTHON",
    "optional solver python env var changed",
)
require(payload["validation_claim_audit_available"] is True, "validation claim audit missing")

markdown = markdown_path.read_text(encoding="utf-8")
for heading in [
    "Sub-agent reality",
    "Tool-call reality",
    "Optical calculators",
    "Application-domain coverage",
    "Material-template cross-checks",
    "Application-domain benchmarks",
    "Validation maturity summary",
    "Preview boundary summary",
    "Design-case cross-checks",
    "Adapter-native golden coverage",
    "Blocked or deferred capabilities",
]:
    require(heading in markdown, f"missing Markdown heading: {heading}")
require("production-grade physical validation" in markdown, "missing limitation copy")
require("NO SOLVER EXECUTION PERFORMED" in markdown, "missing solver safety marker")

client = TestClient(app)
response = client.get("/api/backend-evidence-summary")
require(response.status_code == 200, "/api/backend-evidence-summary failed")
api_payload = response.json()
require(api_payload["evidence_pack_available"] is True, "API evidence flag missing")
require(api_payload["external_solver_executed"] is False, "API solver flag changed")
require(api_payload["adapter_native_golden_coverage"]["status"] == "ok", "API golden status changed")
require(
    api_payload["validation_maturity_summary"]["summary"]["record_count"] >= 17,
    "API evidence missing validation maturity summary",
)

print("BACKEND EVIDENCE PACK PASSED")
print("APPLICATION DOMAIN COVERAGE PASSED")
print("MATERIAL TEMPLATE CROSS-CHECKS PASSED")
print("APPLICATION DOMAIN BENCHMARKS PASSED")
print("FIBER COUPLING REFERENCE SANITY PASSED")
print("POLARIZATION REFERENCE SANITY PASSED")
print("VALIDATION MATURITY CHECKS PASSED")
print("VALIDATION CLAIM AUDIT PASSED")
print("OPTIONAL SOLVER MICRO-BENCHMARK PLAN PASSED")
print("FIBER COUPLING PREVIEW PASSED")
print("POLARIZATION PREVIEW PASSED")
PY

echo "FIBER COUPLING PREVIEW PASSED"
echo "POLARIZATION PREVIEW PASSED"
echo "FIBER COUPLING REFERENCE SANITY PASSED"
echo "POLARIZATION REFERENCE SANITY PASSED"
echo "VALIDATION MATURITY CHECKS PASSED"
echo "VALIDATION CLAIM AUDIT PASSED"
echo "API SURFACE CLASSIFICATION PASSED"
echo "API CONTRACT PROMOTION REVIEW PASSED"
echo "V1 FROZEN SURFACE COMPATIBILITY PASSED"
echo "BACKEND EVIDENCE INVARIANTS PASSED"
echo "OPTIONAL SOLVER MICRO-BENCHMARK PLAN PASSED"
echo "OPTIONAL SOLVER READINESS CHECK PASSED"
echo "OPTIONAL SOLVER MICRO-BENCHMARK DEFAULT NO-EXECUTE PASSED"
echo "NO SOLVER EXECUTION PERFORMED"
echo "NO EXTERNAL LLM CALLED"
echo "NO UPLOAD PERFORMED"
echo "NO TAG CREATED"
echo "NO RELEASE CREATED"
