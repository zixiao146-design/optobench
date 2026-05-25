# Gmsh Smoke Gate

Phase 7A introduces a Gmsh local mesh smoke gate. The gate is recorded in
`validation/solver/gmsh_smoke_gate.json` and starts as `not_approved`.

## Modes

| Mode | Runs Gmsh | Purpose |
|---|---:|---|
| dry-run | no | Write a minimal `.geo` preview and evidence files |
| mock | no | Return deterministic mocked mesh stats |
| live | yes, only after explicit opt-in | Generate a tiny local `.msh` mesh smoke artifact |

Default CI, pytest, `make check`, and readiness suite paths must use only
detection, dry-run, or mock behavior. They must not run Gmsh.

## Live Gate

Live Gmsh smoke requires all of the following:

- `--live`
- `--i-understand-this-runs-local-solver`
- `OSA_ENABLE_LOCAL_SOLVER_EXECUTION=1`
- `OSA_ENABLE_GMSH_SMOKE=1`
- a detectable `gmsh` executable

The API intentionally exposes only dry-run and mock endpoints. It does not
expose a live Gmsh execution endpoint.

## Safety Boundaries

- No solver execution by default.
- No external LLM call.
- No upload.
- No tag or release action.
- No optical correctness claim.
- No production validation claim.

Gmsh smoke evidence is local path evidence only. It does not validate optical
physics, convergence, or production readiness.
