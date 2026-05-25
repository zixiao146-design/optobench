"""Local solver runtime detection without solver execution."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field


DETECTION_TIMEOUT_SECONDS = 5
SUPPORTED_SOLVERS = ("gmsh", "meep", "mpb", "elmer")


class SolverRuntimeInfo(BaseModel):
    """Availability metadata for a local solver runtime.

    Detection may run a version command or Python import check, but it never runs
    a simulation or creates solver output artifacts.
    """

    name: str
    executable: str | None = None
    available: bool = False
    version: str | None = None
    version_command: list[str] = Field(default_factory=list)
    detection_status: str = "not_detected_not_executed"
    warnings: list[str] = Field(default_factory=list)
    execution_supported: bool = False
    default_execution_enabled: bool = False


class SolverRuntimeRegistryResult(BaseModel):
    """Registry summary for local solver runtime detection."""

    solvers: list[SolverRuntimeInfo] = Field(default_factory=list)
    default_solver_execution_enabled: bool = False
    optional_solver_execution_required: bool = True
    safety_flags: dict[str, bool] = Field(default_factory=dict)


@dataclass(frozen=True)
class _SolverDefinition:
    name: str
    executable_names: tuple[str, ...]
    version_commands: tuple[tuple[str, ...], ...]
    module_name: str | None = None
    execution_supported: bool = False


_SOLVERS: dict[str, _SolverDefinition] = {
    "gmsh": _SolverDefinition(
        name="gmsh",
        executable_names=("gmsh",),
        version_commands=(("gmsh", "--version"),),
        module_name="gmsh",
        execution_supported=True,
    ),
    "meep": _SolverDefinition(
        name="meep",
        executable_names=("meep",),
        version_commands=(
            ("meep", "--version"),
            (
                sys.executable,
                "-c",
                "import meep; print(getattr(meep, '__version__', 'importable'))",
            ),
        ),
        module_name="meep",
        execution_supported=False,
    ),
    "mpb": _SolverDefinition(
        name="mpb",
        executable_names=("mpb",),
        version_commands=(("mpb", "--version"),),
        module_name=None,
        execution_supported=False,
    ),
    "elmer": _SolverDefinition(
        name="elmer",
        executable_names=("ElmerSolver",),
        version_commands=(("ElmerSolver", "-v"), ("ElmerSolver", "--version")),
        module_name=None,
        execution_supported=False,
    ),
}


def detect_solver_runtime(name: str) -> SolverRuntimeInfo:
    """Detect one supported solver runtime.

    Unknown solver names return a non-available entry instead of raising, so API
    callers can render a stable diagnostic rather than a 500.
    """

    key = _normalize_solver_name(name)
    definition = _SOLVERS.get(key)
    if definition is None:
        return SolverRuntimeInfo(
            name=key,
            detection_status="unsupported_not_executed",
            warnings=[f"Unsupported solver runtime '{name}'."],
        )

    executable = _find_executable(definition.executable_names)
    module_detected = _module_detected(definition.module_name)
    command_labels = [_command_label(command) for command in definition.version_commands]
    warnings: list[str] = []
    version: str | None = None

    command_to_run = _select_version_command(definition, executable, module_detected)
    if command_to_run:
        version, command_warnings = _run_version_command(command_to_run)
        warnings.extend(command_warnings)
    elif module_detected:
        version = "python_module_detected"

    available = bool(executable or module_detected)
    if available and version:
        detection_status = "available_detected_not_executed"
    elif available:
        detection_status = "available_version_unknown_not_executed"
    else:
        detection_status = "not_detected_not_executed"
        warnings.append(f"{definition.name} was not detected on PATH.")
        if definition.module_name:
            warnings.append(f"Python module '{definition.module_name}' was not detected.")

    return SolverRuntimeInfo(
        name=definition.name,
        executable=executable,
        available=available,
        version=version,
        version_command=command_labels,
        detection_status=detection_status,
        warnings=warnings,
        execution_supported=definition.execution_supported,
        default_execution_enabled=False,
    )


def detect_all_solver_runtimes() -> list[SolverRuntimeInfo]:
    """Detect all supported local solver runtimes without running solvers."""

    return [detect_solver_runtime(name) for name in SUPPORTED_SOLVERS]


def get_solver_runtime_registry() -> SolverRuntimeRegistryResult:
    """Return the local solver runtime registry with default safety flags."""

    return SolverRuntimeRegistryResult(
        solvers=detect_all_solver_runtimes(),
        default_solver_execution_enabled=False,
        optional_solver_execution_required=True,
        safety_flags={
            "network_call_performed": False,
            "external_llm_called": False,
            "solver_simulation_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
        },
    )


def _normalize_solver_name(name: str) -> str:
    normalized = (name or "").strip().lower()
    if normalized == "elmersolver":
        return "elmer"
    return normalized


def _find_executable(candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        path = shutil.which(candidate)
        if path:
            return path
    return None


def _module_detected(module_name: str | None) -> bool:
    if not module_name:
        return False
    try:
        return importlib.util.find_spec(module_name) is not None
    except Exception:
        return False


def _select_version_command(
    definition: _SolverDefinition,
    executable: str | None,
    module_detected: bool,
) -> list[str] | None:
    if executable:
        for command in definition.version_commands:
            if command[0] in definition.executable_names:
                return [executable, *command[1:]]
    if definition.module_name and module_detected:
        for command in definition.version_commands:
            if command[0] == sys.executable:
                return list(command)
    return None


def _run_version_command(command: list[str]) -> tuple[str | None, list[str]]:
    try:
        completed = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=DETECTION_TIMEOUT_SECONDS,
            check=False,
        )
    except Exception as exc:  # noqa: BLE001 - detection must not fail API callers.
        return None, [f"Version detection failed: {exc}"]

    output = (completed.stdout or completed.stderr or "").strip()
    if completed.returncode != 0:
        return None, [
            f"Version command returned {completed.returncode}; solver was not executed.",
            _preview(output),
        ]
    return _preview(output, limit=160) or "version_command_succeeded", []


def _command_label(command: tuple[str, ...]) -> str:
    return " ".join(command)


def _preview(text: str, *, limit: int = 240) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3] + "..."
