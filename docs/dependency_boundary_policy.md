# Dependency Boundary Policy

## Current state

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- PyPI publication approval: not granted
- Upload command authorized: no

## Default dependency boundary

The default Python package install must not require external solvers, external
LLM providers, proprietary solver software, or frontend build dependencies.

- External solvers are not default dependencies.
- External LLM providers are not default dependencies.
- Proprietary solvers are not default dependencies.
- Frontend dependencies are separate under `frontend/` and are not Python
  package dependencies.
- The `optical-spec` console script must remain usable without solver packages.

## Optional solver boundary

Gmsh, Meep, MPB, Optiland, and Elmer remain optional/manual validation paths.
The recorded optional solver evidence for Gmsh, Optiland, Meep, and MPB is
historical smoke evidence only. Elmer remains deferred and is not Level 3.

PyPI publication does not imply solver availability. A user installing the
Python package from a package index should not receive Meep, MPB, Gmsh,
Optiland, Elmer, COMSOL, Zemax, Lumerical, or frontend packages by default.

## Audits

- Packaging metadata audit: `python scripts/audit_packaging_metadata.py`
- Package contents audit after local build:
  `python -m build && python scripts/audit_package_contents.py`
- Runtime environment audit: `python scripts/audit_runtime_environment.py`
- Clean install matrix audit after local build:
  `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`

Both audits are local-only. Each audit does not upload, publish, create
tags/releases, run solvers, or call external LLMs.

The runtime compatibility matrix is `docs/runtime_compatibility_matrix.md`.
The clean install matrix is `docs/clean_install_matrix.md`. Clean wheel/sdist
install smoke must not install frontend dependencies and must not run solvers.
