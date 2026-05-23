#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

REPORT_PATH="${OSA_READINESS_SUITE_REPORT:-}"
SKIP_BUILD="${OSA_READINESS_SUITE_SKIP_BUILD:-0}"
SKIP_PYTEST="${OSA_READINESS_SUITE_SKIP_PYTEST:-0}"
STATUS_FILE="$(mktemp "${TMPDIR:-/tmp}/osa-rc9-v1-readiness-suite.XXXXXX")"
STARTED_AT="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

PASSED=0
FAILED=0
SKIPPED=0
OVERALL_STATUS=0

cleanup() {
  rm -f "${STATUS_FILE}"
}
trap cleanup EXIT

PROJECT_VERSION="$(python - <<'PY'
import tomllib
from pathlib import Path

with Path("pyproject.toml").open("rb") as handle:
    data = tomllib.load(handle)
print(data["project"]["version"])
PY
)"
if git for-each-ref --format='%(refname:short)' refs/tags/v0.9.0rc9 | grep -qx "v0.9.0rc9"; then
  RC9_TAG_PRESENT="1"
else
  RC9_TAG_PRESENT="0"
fi
if command -v gh >/dev/null 2>&1 && gh release view v0.9.0rc9 >/dev/null 2>&1; then
  RC9_GITHUB_RELEASE_PRESENT="1"
else
  RC9_GITHUB_RELEASE_PRESENT="0"
fi

for solver_opt_in in \
  OSA_RUN_OPTIONAL_GMSH_VALIDATION \
  OSA_RUN_OPTIONAL_MEEP_VALIDATION \
  OSA_RUN_OPTIONAL_MPB_VALIDATION \
  OSA_RUN_OPTIONAL_OPTILAND_VALIDATION \
  OSA_RUN_OPTIONAL_ELMER_VALIDATION
do
  if [[ "${!solver_opt_in:-0}" != "0" && -n "${!solver_opt_in:-}" ]]; then
    echo "Refusing to run readiness suite with optional solver execution enabled: ${solver_opt_in}" >&2
    exit 2
  fi
done

record_check() {
  local name="$1"
  local status="$2"
  local exit_code="$3"
  local command="$4"
  python - "${STATUS_FILE}" "${name}" "${status}" "${exit_code}" "${command}" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
entry = {
    "name": sys.argv[2],
    "status": sys.argv[3],
    "exit_code": int(sys.argv[4]),
    "command": sys.argv[5],
}
with path.open("a", encoding="utf-8") as handle:
    handle.write(json.dumps(entry, sort_keys=True) + "\n")
PY
}

run_check() {
  local name="$1"
  shift
  local command="$*"
  echo
  echo "==> ${name}"
  if "$@"; then
    PASSED=$((PASSED + 1))
    record_check "${name}" "passed" "0" "${command}"
  else
    local code=$?
    FAILED=$((FAILED + 1))
    OVERALL_STATUS=1
    record_check "${name}" "failed" "${code}" "${command}"
    echo "FAILED: ${name} (exit ${code})" >&2
  fi
}

skip_check() {
  local name="$1"
  local reason="$2"
  echo
  echo "==> ${name}"
  echo "SKIPPED: ${reason}"
  SKIPPED=$((SKIPPED + 1))
  record_check "${name}" "skipped" "0" "${reason}"
}

write_report() {
  if [[ -z "${REPORT_PATH}" ]]; then
    return
  fi
  python - "${REPORT_PATH}" "${STATUS_FILE}" "${PROJECT_VERSION}" "${STARTED_AT}" \
    "${PASSED}" "${FAILED}" "${SKIPPED}" "${RC9_TAG_PRESENT}" \
    "${RC9_GITHUB_RELEASE_PRESENT}" <<'PY'
import json
import sys
from pathlib import Path

report_path = Path(sys.argv[1])
status_path = Path(sys.argv[2])
project_version = sys.argv[3]
started_at = sys.argv[4]
passed = int(sys.argv[5])
failed = int(sys.argv[6])
skipped = int(sys.argv[7])
tag_present = sys.argv[8] == "1"
github_release_present = sys.argv[9] == "1"

checks = []
if status_path.exists():
    checks = [
        json.loads(line)
        for line in status_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

report = {
    "schema_version": "rc9_v1_readiness_suite.v0.1",
    "current_public_prerelease": "v0.9.0rc8",
    "main_development_version": project_version,
    "started_at": started_at,
    "checks": checks,
    "passed": passed,
    "failed": failed,
    "skipped": skipped,
    "no_solver_execution_by_default": True,
    "no_upload": True,
    "no_tag": True,
    "no_automation_tag": True,
    "tag_exists_from_manual_maintainer_action": tag_present,
    "no_release": True,
    "no_automation_release": True,
    "github_release_exists_from_manual_maintainer_action": github_release_present,
}
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
}

echo "rc9 / v1 readiness suite for optical-spec-agent ${PROJECT_VERSION}"
echo "Default path: no solver execution, no upload, no tag creation, no release creation."

run_check "CI coverage status" python scripts/check_ci_coverage_status.py
run_check "rc9 release approval status" python scripts/check_rc9_release_approval_status.py
run_check "CI workflow audit" python scripts/audit_ci_workflows.py
run_check "Runtime environment audit" python scripts/audit_runtime_environment.py
run_check "Packaging metadata audit" python scripts/audit_packaging_metadata.py
run_check "API surface classification" python scripts/check_api_surface_classification.py
run_check "v1 frozen surface compatibility" python scripts/check_v1_0_frozen_surface_compatibility.py
run_check "Backend evidence invariants" python scripts/check_backend_evidence_invariants.py
run_check "Validation claim audit" python scripts/audit_validation_claims.py
run_check "Application domain benchmarks" python scripts/evaluate_application_domain_benchmarks.py
run_check "Sub-agent audit" python scripts/audit_sub_agents.py
run_check "Optional solver wrapper default no-execute" ./scripts/run_optional_solver_micro_benchmarks.sh
run_check "Backend capability smoke" ./scripts/smoke_backend_capabilities.sh
run_check "Backend report smoke" ./scripts/smoke_backend_report.sh
run_check "Backend evidence pack smoke" ./scripts/smoke_backend_evidence_pack.sh
run_check "API fixture check" python scripts/check_api_fixtures.py
run_check "API smoke" ./scripts/smoke_agent_api.sh

if [[ "${SKIP_PYTEST}" == "1" ]]; then
  skip_check "pytest" "OSA_READINESS_SUITE_SKIP_PYTEST=1"
else
  run_check "pytest" python -m pytest
fi

if [[ "${SKIP_BUILD}" == "1" ]]; then
  skip_check "build" "OSA_READINESS_SUITE_SKIP_BUILD=1"
  skip_check "package contents audit" "requires local build; OSA_READINESS_SUITE_SKIP_BUILD=1"
else
  run_check "build" python -m build
  run_check "package contents audit" python scripts/audit_package_contents.py
fi

run_check "make check" make check

QUALITY_ENV=(env)
if [[ "${SKIP_PYTEST}" == "1" ]]; then
  QUALITY_ENV+=(OSA_SKIP_PYTEST=1)
fi
if [[ "${SKIP_BUILD}" == "1" ]]; then
  QUALITY_ENV+=(OSA_SKIP_BUILD=1)
fi
run_check "quality gates" "${QUALITY_ENV[@]}" ./scripts/run_quality_gates.sh

write_report

echo
echo "Readiness suite summary:"
echo "- passed: ${PASSED}"
echo "- failed: ${FAILED}"
echo "- skipped: ${SKIPPED}"
echo "NO SOLVER EXECUTION PERFORMED"
echo "NO UPLOAD PERFORMED"
if [[ "${RC9_TAG_PRESENT}" == "1" ]]; then
  echo "NO AUTOMATION TAG CREATED"
  echo "TAG EXISTS FROM MANUAL MAINTAINER ACTION"
else
  echo "NO TAG CREATED"
fi
echo "NO RELEASE CREATED"
if [[ "${RC9_GITHUB_RELEASE_PRESENT}" == "1" ]]; then
  echo "NO AUTOMATION RELEASE CREATED"
  echo "GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION"
fi

if [[ "${OVERALL_STATUS}" == "0" ]]; then
  echo "RC9 V1 READINESS SUITE PASSED"
else
  echo "RC9 V1 READINESS SUITE FAILED" >&2
fi

exit "${OVERALL_STATUS}"
