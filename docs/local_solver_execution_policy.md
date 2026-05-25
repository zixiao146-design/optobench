# Local Solver Execution Policy

The project remains local-first and no-execute-by-default. Phase 7A prepares a
small bridge toward local open-source solver runtime evidence, but it does not
make solver execution part of default CI, pytest, `make check`, readiness, API,
or Agent Studio workflows.

## Default Policy

- Detect runtimes only.
- Dry-run or mock Gmsh smoke only.
- Do not run Meep, MPB, or Elmer.
- Do not run Gmsh unless explicit live gates are present.
- Do not call external LLMs.
- Do not upload packages or artifacts.
- Do not create or modify tags/releases.

## Approved Phase 7A Surface

- `GET /api/solvers/runtime`
- `POST /api/solvers/gmsh-smoke/dry-run`
- `POST /api/solvers/gmsh-smoke/mock`
- `optical-spec solver-runtime --json`
- `optical-spec gmsh-smoke --dry-run --json`
- `optical-spec gmsh-smoke --mock --json`
- `scripts/run_gmsh_smoke.py --dry-run|--mock`

The API deliberately does not expose live solver execution.

## Manual Live Gmsh Gate

Live Gmsh smoke is a manual opt-in path guarded by:

- `OSA_ENABLE_LOCAL_SOLVER_EXECUTION=1`
- `OSA_ENABLE_GMSH_SMOKE=1`
- `--live`
- `--i-understand-this-runs-local-solver`

The live result, when approved and run, is local mesh path smoke evidence only.
It does not prove optical correctness or production readiness.

## Future Work

- Add richer mesh sanity diagnostics for Gmsh.
- Add explicit approval records for any future live run.
- Add Meep/MPB runtime smoke only after separate approval.
- Keep Elmer detection separate until a maintainable local runtime is available.
