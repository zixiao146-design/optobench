# PyPI Metadata Readiness Audit

## Current status

- Package name: `optical-spec-agent`
- Version: `0.9.0rc9.dev0`
- Current public prerelease: v0.9.0rc8
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- TestPyPI upload for 0.9.0rc9.dev0: not performed
- PyPI publication approval: not granted
- Upload command authorized: no

## Metadata areas

- README / long description readiness: `README.md` exists and is the project
  long description source.
- License: MIT metadata is present and `LICENSE` exists.
- Classifiers: not required for this audit, but should be reviewed before any
  future publication decision.
- Console script: `optical-spec` is declared in `pyproject.toml`.
- Dependency boundary: default dependencies do not include external solvers,
  proprietary solvers, external LLM providers, or frontend packages.
- Package contents: wheel/sdist should include the Python package and CLI/API
  modules, and should not include generated frontend or cache artifacts.
- Runtime compatibility: `docs/runtime_compatibility_matrix.md` records Python
  version expectations from `pyproject.toml` and keeps support claims limited.
- Clean install: `docs/clean_install_matrix.md` records source, wheel, and sdist
  install smoke expectations without solver or frontend execution.

## Metadata risks

- PyPI version files are permanent for a version.
- Bad metadata may require a new package version.
- PyPI publication can imply greater user-facing maturity than the project
  claims.
- PyPI publication does not imply production-grade validation, solver
  availability, formal convergence proof, or optical correctness.

## Current recommendation

Keep PyPI deferred. No upload command is authorized. Use
`python scripts/audit_packaging_metadata.py` before publication discussions and
`python scripts/audit_runtime_environment.py` in the active environment. After a
local build, run `python scripts/audit_package_contents.py` and
`OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`.
