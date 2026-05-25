"""Gmsh local mesh smoke evidence helpers.

The default paths are dry-run/mock only. Live Gmsh execution requires both an
explicit function/CLI acknowledgement and environment gates.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
from typing import Any

from optical_spec_agent.solvers.runtime import detect_solver_runtime


DEFAULT_OUTPUT_DIR = Path("/tmp/osa-gmsh-smoke")
LOCAL_SOLVER_ENV = "OSA_ENABLE_LOCAL_SOLVER_EXECUTION"
GMSH_SMOKE_ENV = "OSA_ENABLE_GMSH_SMOKE"
GMSH_GEO_FILENAME = "gmsh_smoke.geo"
GMSH_MESH_FILENAME = "gmsh_smoke.msh"
EVIDENCE_JSON_FILENAME = "gmsh_smoke_evidence.json"
EVIDENCE_MD_FILENAME = "gmsh_smoke_evidence.md"

NON_CLAIMS = [
    "Local solver smoke evidence only.",
    "Not production validation.",
    "Not production-grade physical validation.",
    "Not a formal convergence proof.",
    "Not optical correctness proof.",
]


def run_gmsh_smoke(
    *,
    mode: str,
    output_dir: Path | str = DEFAULT_OUTPUT_DIR,
    understand_this_runs_local_solver: bool = False,
) -> dict[str, Any]:
    """Run a dry-run, mock, or gated live Gmsh smoke path."""

    normalized_mode = mode.strip().lower()
    if normalized_mode not in {"dry_run", "dry-run", "mock", "live"}:
        return _blocked_evidence(
            mode=normalized_mode or "unspecified",
            output_dir=Path(output_dir),
            failures=["mode must be dry_run, mock, or live."],
        )
    if normalized_mode == "dry-run":
        normalized_mode = "dry_run"

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    geo_path = output_path / GMSH_GEO_FILENAME
    geo_path.write_text(minimal_gmsh_geo(), encoding="utf-8")

    runtime = detect_solver_runtime("gmsh")
    if normalized_mode == "dry_run":
        return _base_evidence(
            status="pass",
            mode="dry_run",
            runtime=runtime.model_dump(mode="json"),
            generated_files=[GMSH_GEO_FILENAME],
            mesh_stats={"node_count": None, "element_count": None, "parse_status": "not_applicable_dry_run"},
            command_redacted="not executed (dry-run)",
            exit_code=None,
            stdout_preview="",
            stderr_preview="",
            solver_execution_performed=False,
        )

    if normalized_mode == "mock":
        return _base_evidence(
            status="pass",
            mode="mock",
            runtime=runtime.model_dump(mode="json"),
            generated_files=[GMSH_GEO_FILENAME],
            mesh_stats={"node_count": 4, "element_count": 2, "parse_status": "mocked"},
            command_redacted="not executed (mock)",
            exit_code=None,
            stdout_preview="",
            stderr_preview="",
            solver_execution_performed=False,
        )

    failures = _live_gate_failures(
        understand_this_runs_local_solver=understand_this_runs_local_solver,
        solver_available=runtime.available,
    )
    if failures:
        return _blocked_evidence(
            mode="live",
            output_dir=output_path,
            failures=failures,
            runtime=runtime.model_dump(mode="json"),
            generated_files=[GMSH_GEO_FILENAME],
        )

    mesh_path = output_path / GMSH_MESH_FILENAME
    command = [
        runtime.executable or "gmsh",
        "-2",
        "-format",
        "msh2",
        "-o",
        str(mesh_path),
        str(geo_path),
    ]
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
        check=False,
    )
    mesh_stats = parse_msh_counts(mesh_path) if mesh_path.exists() else {
        "node_count": None,
        "element_count": None,
        "parse_status": "mesh_file_not_generated",
    }
    status = "pass" if completed.returncode == 0 and mesh_path.exists() else "fail"
    return _base_evidence(
        status=status,
        mode="live",
        runtime=runtime.model_dump(mode="json"),
        generated_files=[GMSH_GEO_FILENAME, GMSH_MESH_FILENAME] if mesh_path.exists() else [GMSH_GEO_FILENAME],
        mesh_stats=mesh_stats,
        command_redacted=f"gmsh -2 -format msh2 -o {GMSH_MESH_FILENAME} {GMSH_GEO_FILENAME}",
        exit_code=completed.returncode,
        stdout_preview=_redacted_preview(completed.stdout),
        stderr_preview=_redacted_preview(completed.stderr),
        solver_execution_performed=True,
    )


def write_gmsh_smoke_evidence(
    evidence: dict[str, Any],
    *,
    output_dir: Path | str = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Write deterministic JSON and Markdown evidence files."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    json_path = output_path / EVIDENCE_JSON_FILENAME
    markdown_path = output_path / EVIDENCE_MD_FILENAME
    json_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown_path.write_text(render_gmsh_smoke_markdown(evidence), encoding="utf-8")
    return {"json": json_path, "markdown": markdown_path}


def render_gmsh_smoke_markdown(evidence: dict[str, Any]) -> str:
    """Render a compact Markdown evidence summary."""

    mesh_stats = evidence.get("mesh_stats", {})
    safety = evidence.get("safety_flags", {})
    non_claims = "\n".join(f"- {item}" for item in evidence.get("non_claims", NON_CLAIMS))
    return "\n".join(
        [
            "# Gmsh Smoke Evidence",
            "",
            f"- Status: {evidence.get('status')}",
            f"- Mode: {evidence.get('mode')}",
            f"- Solver: {evidence.get('solver')}",
            f"- Solver available: {evidence.get('solver_available')}",
            f"- Solver version: {evidence.get('solver_version') or 'unknown'}",
            f"- Command: `{evidence.get('command_redacted')}`",
            f"- Exit code: {evidence.get('exit_code')}",
            f"- Generated files: {', '.join(evidence.get('generated_files', [])) or 'none'}",
            f"- Node count: {mesh_stats.get('node_count')}",
            f"- Element count: {mesh_stats.get('element_count')}",
            f"- Solver execution performed: {safety.get('solver_execution_performed')}",
            f"- Network call performed: {safety.get('network_call_performed')}",
            f"- External LLM called: {safety.get('external_llm_called')}",
            f"- Upload performed: {safety.get('upload_performed')}",
            f"- Tag/release action performed: {safety.get('tag_or_release_action_performed')}",
            "",
            "## Non-Claims",
            non_claims,
            "",
        ]
    )


def minimal_gmsh_geo() -> str:
    """Return a tiny deterministic Gmsh geometry for mesh smoke."""

    return """// Minimal local Gmsh mesh smoke geometry.
// Generated by optical-spec-agent. This is path smoke only.
SetFactory("OpenCASCADE");
lc = 0.2;
Point(1) = {0, 0, 0, lc};
Point(2) = {1, 0, 0, lc};
Point(3) = {1, 1, 0, lc};
Point(4) = {0, 1, 0, lc};
Line(1) = {1, 2};
Line(2) = {2, 3};
Line(3) = {3, 4};
Line(4) = {4, 1};
Curve Loop(1) = {1, 2, 3, 4};
Plane Surface(1) = {1};
Physical Surface("unit_square") = {1};
Physical Curve("boundary") = {1, 2, 3, 4};
Mesh 2;
"""


def parse_msh_counts(path: Path) -> dict[str, Any]:
    """Parse node/element counts from a simple MSH2 file."""

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return {"node_count": None, "element_count": None, "parse_status": f"read_error: {exc}"}

    return {
        "node_count": _count_after_marker(lines, "$Nodes"),
        "element_count": _count_after_marker(lines, "$Elements"),
        "parse_status": "parsed_msh2_counts",
    }


def _count_after_marker(lines: list[str], marker: str) -> int | None:
    try:
        index = lines.index(marker)
        return int(lines[index + 1].strip())
    except (ValueError, IndexError):
        return None


def _live_gate_failures(
    *,
    understand_this_runs_local_solver: bool,
    solver_available: bool,
) -> list[str]:
    failures: list[str] = []
    if not understand_this_runs_local_solver:
        failures.append("Missing --i-understand-this-runs-local-solver confirmation.")
    if os.environ.get(LOCAL_SOLVER_ENV) != "1":
        failures.append(f"{LOCAL_SOLVER_ENV}=1 is required for live local solver execution.")
    if os.environ.get(GMSH_SMOKE_ENV) != "1":
        failures.append(f"{GMSH_SMOKE_ENV}=1 is required for live Gmsh smoke.")
    if not solver_available:
        failures.append("gmsh executable was not detected.")
    return failures


def _blocked_evidence(
    *,
    mode: str,
    output_dir: Path,
    failures: list[str],
    runtime: dict[str, Any] | None = None,
    generated_files: list[str] | None = None,
) -> dict[str, Any]:
    runtime = runtime or detect_solver_runtime("gmsh").model_dump(mode="json")
    return _base_evidence(
        status="blocked",
        mode=mode,
        runtime=runtime,
        generated_files=generated_files or [],
        mesh_stats={"node_count": None, "element_count": None, "parse_status": "not_run_blocked"},
        command_redacted="not executed (gate blocked)",
        exit_code=None,
        stdout_preview="",
        stderr_preview="; ".join(failures),
        solver_execution_performed=False,
        failures=failures,
    )


def _base_evidence(
    *,
    status: str,
    mode: str,
    runtime: dict[str, Any],
    generated_files: list[str],
    mesh_stats: dict[str, Any],
    command_redacted: str,
    exit_code: int | None,
    stdout_preview: str,
    stderr_preview: str,
    solver_execution_performed: bool,
    failures: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": "gmsh_smoke_evidence.v0.1",
        "status": status,
        "mode": mode,
        "solver": "gmsh",
        "gate_status": "not_approved" if mode != "live" else "manual_opt_in_gate_checked",
        "solver_available": bool(runtime.get("available")),
        "solver_version": runtime.get("version"),
        "command_redacted": command_redacted,
        "exit_code": exit_code,
        "generated_files": generated_files,
        "mesh_stats": mesh_stats,
        "stdout_preview": stdout_preview,
        "stderr_preview": stderr_preview,
        "failures": failures or [],
        "safety_flags": {
            "network_call_performed": False,
            "external_llm_called": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "solver_execution_performed": solver_execution_performed,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
        },
        "non_claims": NON_CLAIMS,
    }


def _redacted_preview(text: str | None, *, limit: int = 800) -> str:
    if not text:
        return ""
    compact = text.replace("\x00", "").strip()
    for token in ("DASHSCOPE_API_KEY", "OPENAI_API_KEY"):
        compact = compact.replace(token, f"{token}=<redacted>")
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."
