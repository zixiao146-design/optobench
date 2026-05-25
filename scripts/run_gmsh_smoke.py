#!/usr/bin/env python3
"""Run local Gmsh smoke evidence paths.

Default and CI-safe paths are dry-run/mock only. Live Gmsh execution requires
both environment gates and an explicit acknowledgement flag.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.solvers.gmsh_smoke import (  # noqa: E402
    DEFAULT_OUTPUT_DIR,
    run_gmsh_smoke,
    write_gmsh_smoke_evidence,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Generate .geo preview only; do not run gmsh.")
    mode.add_argument("--mock", action="store_true", help="Return mocked mesh stats; do not run gmsh.")
    mode.add_argument("--live", action="store_true", help="Attempt gated local gmsh execution.")
    parser.add_argument(
        "--i-understand-this-runs-local-solver",
        action="store_true",
        help="Required acknowledgement for --live mode.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for .geo and evidence files. Defaults to /tmp.",
    )
    parser.add_argument("--json", action="store_true", help="Print evidence JSON to stdout.")
    args = parser.parse_args()

    if args.dry_run:
        selected_mode = "dry_run"
    elif args.mock:
        selected_mode = "mock"
    elif args.live:
        selected_mode = "live"
    else:
        selected_mode = "unspecified"

    evidence = run_gmsh_smoke(
        mode=selected_mode,
        output_dir=args.output_dir,
        understand_this_runs_local_solver=args.i_understand_this_runs_local_solver,
    )
    files = write_gmsh_smoke_evidence(evidence, output_dir=args.output_dir)
    evidence["evidence_files"] = {key: path.name for key, path in files.items()}

    if args.json:
        print(json.dumps(evidence, indent=2, ensure_ascii=False))
    else:
        print(f"Gmsh smoke status: {evidence['status']}")
        print(f"Mode: {evidence['mode']}")
        print(f"Solver execution performed: {evidence['safety_flags']['solver_execution_performed']}")
        print(f"Evidence JSON: {files['json']}")
        print(f"Evidence Markdown: {files['markdown']}")
        for failure in evidence.get("failures", []):
            print(f"ERROR: {failure}")

    return 0 if evidence["status"] in {"pass", "warn"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
