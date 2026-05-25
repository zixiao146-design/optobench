"""Local open-source solver runtime detection helpers."""

from optical_spec_agent.solvers.gmsh_smoke import (
    run_gmsh_smoke,
    write_gmsh_smoke_evidence,
)
from optical_spec_agent.solvers.runtime import (
    SolverRuntimeInfo,
    SolverRuntimeRegistryResult,
    detect_all_solver_runtimes,
    detect_solver_runtime,
    get_solver_runtime_registry,
)

__all__ = [
    "SolverRuntimeInfo",
    "SolverRuntimeRegistryResult",
    "detect_all_solver_runtimes",
    "detect_solver_runtime",
    "get_solver_runtime_registry",
    "run_gmsh_smoke",
    "write_gmsh_smoke_evidence",
]
