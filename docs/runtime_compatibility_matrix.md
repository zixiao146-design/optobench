# Runtime Compatibility Matrix

## Current package state

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- PyPI publication approval: not granted
- TestPyPI upload for 0.9.0rc9.dev0: not performed

## Python compatibility

- Source of truth: `pyproject.toml` `requires-python`.
- Current requirement: `>=3.11`.
- Current local verification records the active Python executable and version
  through `python scripts/audit_runtime_environment.py`.
- Compatibility claims should stay limited to tested or CI-covered versions.
- Python version support should not be overclaimed from a single local run.

## Runtime dependency layers

| Layer | Scope | Default Python install? | Notes |
| --- | --- | --- | --- |
| Default Python install | `optical_spec_agent`, CLI, API modules, Pydantic/FastAPI/Typer/Rich/Uvicorn runtime dependencies | yes | Must import without solver, frontend, proprietary solver, or external LLM packages. |
| Test/dev dependencies | pytest, httpx, build and local quality tooling | optional | Installed through extras or local maintainer environments. |
| API runtime dependencies | FastAPI/Uvicorn/Pydantic model and route support | yes | Local Agent API remains candidate/preview classified by public contract docs. |
| Frontend dependencies | React/Vite/Node packages under `frontend/` | no | Separate local frontend environment; not a Python package dependency. |
| Optional solver environments | Gmsh, Meep, MPB, Optiland, Elmer paths | no | Manual validation only; default install and gates do not execute solvers. |
| Optional solver profiles | `OSA_SOLVER_PYTHON` profiles such as `osa-solvers` | no | Import/profile checks and optional micro-benchmarks require explicit approval. |

## Default install guarantees

- No external solver required.
- No external LLM required.
- No proprietary solver required.
- No frontend build required.
- No solver execution by default.
- PyPI publication, if ever approved, would not imply solver availability.

## Optional environments

- `osa-solvers` profile: optional solver Python profile used only for
  explicitly approved readiness checks or optional micro-benchmarks.
- Frontend Node/Vite environment: separate from the Python package and not
  installed by default.
- Optional solver micro-benchmark environments: manual, one-solver-at-a-time,
  approval-gated paths.
- Elmer: deferred and not Level 3.

## Current recommendation

Use this matrix for future PyPI and v1.0 decision review. Do not publish PyPI yet.
Do not treat runtime compatibility evidence as production-grade physical
validation, production-grade solver validation, formal convergence proof, or
optical correctness.

For Python and platform support claims, also review
`docs/python_version_support_policy.md`, `docs/platform_support_policy.md`, and
`docs/ci_coverage_decision_matrix.md`. Current automatic CI coverage remains
ubuntu-latest / Python 3.11; broader Python, macOS CI, and Windows CI expansion
require explicit maintainer approval.
