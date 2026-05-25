# Local Solver Runtime Detection

Phase 7A adds a local runtime registry for open-source solver availability.
The registry detects installed tools and version metadata only. It does not run
solver jobs, generate simulation results, access the network, call an external
LLM, upload artifacts, or create tags/releases.

## Solvers

| Solver | Detection path | Execution status |
|---|---|---|
| Gmsh | `gmsh --version`, plus optional Python module detection | Prepared for manual opt-in mesh smoke only |
| Meep | `meep --version` or Python module import check | Detection only in Phase 7A |
| MPB | `mpb --version` | Detection only in Phase 7A |
| Elmer | `ElmerSolver -v` or `ElmerSolver --version` | Detection only in Phase 7A |

Unavailable solvers are reported as `available=false`. That is not an error for
default tests, API checks, CI, or readiness gates.

## Surfaces

- API: `GET /api/solvers/runtime`
- CLI: `optical-spec solver-runtime --json`
- Python: `optical_spec_agent.solvers.get_solver_runtime_registry()`

All surfaces keep `default_solver_execution_enabled=false` and
`optional_solver_execution_required=true`.

## Non-Claims

Runtime detection is not production validation, not production-grade physical
validation, not a formal convergence proof, and not optical correctness proof.
It only answers whether local runtime entry points appear available.
