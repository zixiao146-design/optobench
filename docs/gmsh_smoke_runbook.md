# Gmsh Smoke Runbook

This runbook covers the Phase 7A local Gmsh mesh smoke path. Use dry-run and
mock for routine checks. Use live mode only after explicit maintainer approval.

## Dry-Run

```bash
python3.11 scripts/run_gmsh_smoke.py \
  --dry-run \
  --json \
  --output-dir /tmp/osa-gmsh-dry-run
```

Expected result:

- writes `gmsh_smoke.geo`
- writes JSON and Markdown evidence
- does not run `gmsh`
- reports `solver_execution_performed=false`

## Mock

```bash
python3.11 scripts/run_gmsh_smoke.py \
  --mock \
  --json \
  --output-dir /tmp/osa-gmsh-mock
```

Expected result:

- writes `gmsh_smoke.geo`
- reports deterministic mocked node/element counts
- does not run `gmsh`
- reports `solver_execution_performed=false`

## Live Manual Opt-In

Live mode is not approved for default automation. When a maintainer explicitly
approves a local manual smoke run, use all gates together:

```bash
OSA_ENABLE_LOCAL_SOLVER_EXECUTION=1 \
OSA_ENABLE_GMSH_SMOKE=1 \
python3.11 scripts/run_gmsh_smoke.py \
  --live \
  --i-understand-this-runs-local-solver \
  --json \
  --output-dir /tmp/osa-gmsh-live
```

Expected result if Gmsh is installed:

- writes `gmsh_smoke.geo`
- runs Gmsh batch mode on the tiny local geometry
- writes `gmsh_smoke.msh` in the output directory
- records exit code, redacted command, version metadata, and parseable mesh
  counts when available

Do not commit generated `.msh` files. Keep live smoke output local unless a
maintainer explicitly asks for a curated evidence summary.

## Troubleshooting

- `status=blocked`: check that the requested mode and live gates are present.
- `gmsh executable was not detected`: install Gmsh locally or use dry-run/mock.
- `mesh_file_not_generated`: inspect redacted stdout/stderr in the evidence.

## Non-Claims

This runbook produces local solver smoke evidence only. It is not production
validation, not production-grade physical validation, not a formal convergence
proof, and not optical correctness proof.
