#!/usr/bin/env bash
set -euo pipefail

OSA_CLEAN_INSTALL_BASE="${OSA_CLEAN_INSTALL_BASE:-/tmp/osa-clean-install-matrix}"
OSA_CLEAN_INSTALL_PYTHON="${OSA_CLEAN_INSTALL_PYTHON:-python3}"

if ! "${OSA_CLEAN_INSTALL_PYTHON}" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
then
  if command -v python3.11 >/dev/null 2>&1; then
    echo "python3 is older than 3.11; using python3.11 for clean install matrix."
    OSA_CLEAN_INSTALL_PYTHON="python3.11"
  else
    echo "ERROR: ${OSA_CLEAN_INSTALL_PYTHON} is older than Python 3.11 and python3.11 was not found." >&2
    exit 1
  fi
fi

PROJECT_VERSION="$("${OSA_CLEAN_INSTALL_PYTHON}" - <<'PY'
import tomllib
from pathlib import Path

with Path("pyproject.toml").open("rb") as handle:
    data = tomllib.load(handle)
print(data["project"]["version"])
PY
)"

if [[ "${PROJECT_VERSION}" != "0.9.0rc9.dev0" ]]; then
  echo "ERROR: clean install matrix expected 0.9.0rc9.dev0, got ${PROJECT_VERSION}" >&2
  exit 1
fi

WHEEL="dist/optical_spec_agent-${PROJECT_VERSION}-py3-none-any.whl"
SDIST="dist/optical_spec_agent-${PROJECT_VERSION}.tar.gz"
WHEEL_VENV="${OSA_CLEAN_INSTALL_BASE}/wheel"
SDIST_VENV="${OSA_CLEAN_INSTALL_BASE}/sdist"

echo "Clean install matrix base: ${OSA_CLEAN_INSTALL_BASE}"
echo "Python executable: ${OSA_CLEAN_INSTALL_PYTHON}"
echo "Project version: ${PROJECT_VERSION}"

rm -rf dist build *.egg-info src/*.egg-info
"${OSA_CLEAN_INSTALL_PYTHON}" -m build

test -f "${WHEEL}"
test -f "${SDIST}"

rm -rf "${WHEEL_VENV}" "${SDIST_VENV}"

"${OSA_CLEAN_INSTALL_PYTHON}" -m venv "${WHEEL_VENV}"
"${WHEEL_VENV}/bin/python" -m pip install --upgrade pip
"${WHEEL_VENV}/bin/python" -m pip install "${WHEEL}"
"${WHEEL_VENV}/bin/python" - "${PROJECT_VERSION}" <<'PY'
import importlib.metadata
import sys
import optical_spec_agent

expected = sys.argv[1]
metadata_version = importlib.metadata.version("optical-spec-agent")
package_version = optical_spec_agent.__version__
if metadata_version != expected or package_version != expected:
    raise SystemExit(
        f"wheel install version mismatch: expected {expected}, "
        f"metadata={metadata_version}, __version__={package_version}"
    )
PY
"${WHEEL_VENV}/bin/optical-spec" --help >/dev/null
"${WHEEL_VENV}/bin/optical-spec" adapter-list --json >/dev/null

"${OSA_CLEAN_INSTALL_PYTHON}" -m venv "${SDIST_VENV}"
"${SDIST_VENV}/bin/python" -m pip install --upgrade pip
"${SDIST_VENV}/bin/python" -m pip install "${SDIST}"
"${SDIST_VENV}/bin/python" - "${PROJECT_VERSION}" <<'PY'
import importlib.metadata
import sys
import optical_spec_agent

expected = sys.argv[1]
metadata_version = importlib.metadata.version("optical-spec-agent")
package_version = optical_spec_agent.__version__
if metadata_version != expected or package_version != expected:
    raise SystemExit(
        f"sdist install version mismatch: expected {expected}, "
        f"metadata={metadata_version}, __version__={package_version}"
    )
PY
"${SDIST_VENV}/bin/optical-spec" --help >/dev/null

cat <<EOF
CLEAN INSTALL MATRIX PASSED
WHEEL INSTALL SMOKE PASSED
SDIST INSTALL SMOKE PASSED
NO SOLVER EXECUTION PERFORMED
NO FRONTEND INSTALL PERFORMED
NO UPLOAD PERFORMED
NO TAG CREATED
NO RELEASE CREATED
EOF
