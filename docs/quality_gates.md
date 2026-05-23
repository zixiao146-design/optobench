# Quality Gates

## Purpose

This document defines repeatable local quality gates for v1.0 readiness and
future release-candidate preparation.

## Current Scope

- Current public prerelease: v0.9.0rc8
- Current package version: `0.9.0rc9`
- PyPI/TestPyPI: PyPI not published / TestPyPI uploaded for 0.9.0rc6.dev0
- v0.9.0rc9 tag: manually created and verified by maintainer

## One-command Local Gate

```bash
./scripts/run_quality_gates.sh
```

Makefile convenience target:

```bash
make quality
```

CI parity and workflow boundaries are documented in
[`ci_quality_gate_parity.md`](ci_quality_gate_parity.md). Release dry-runs are
documented in [`release_dry_run_operations.md`](release_dry_run_operations.md).
Automatic GitHub CI is intentionally kept lightweight in `ci.yml`; benchmark
and extended-test workflows are manual-only so push/PR checks do not depend on
longer report-generation paths.
CI/platform coverage and safety are documented in
[`ci_platform_compatibility_matrix.md`](ci_platform_compatibility_matrix.md),
[`local_vs_ci_verification_coverage.md`](local_vs_ci_verification_coverage.md),
and [`ci_safety_policy.md`](ci_safety_policy.md). The gate also uses
`python scripts/check_ci_coverage_status.py` to verify that the rc9 coverage
status manifest keeps automatic CI at ubuntu-latest / Python 3.11, keeps
Windows deferred, and keeps optional solver CI disabled.
The gate also runs `python scripts/check_rc9_release_approval_status.py` so
the release-draft, version-switch, and manual tag-approval state remains
machine-checkable without permitting automation tag creation, upload, or
release creation.

## Gate Components

- Packaging metadata audit: `python scripts/audit_packaging_metadata.py`.
- Runtime environment audit: `python scripts/audit_runtime_environment.py`.
- CI workflow audit: `python scripts/audit_ci_workflows.py`.
- CI coverage status check: `python scripts/check_ci_coverage_status.py`.
- rc9 release approval status check:
  `python scripts/check_rc9_release_approval_status.py`.
- TestPyPI no-upload preflight.
- Open-source solver validation preflight, availability detection only.
- Gmsh optional validation pilot default preflight, no Gmsh execution.
- Meep optional validation pilot default preflight, no Meep execution.
- MPB optional validation pilot default preflight, no MPB execution and no MPB
  CLI requirement.
- Optiland optional validation pilot default preflight, no Optiland execution.
- Elmer optional validation pilot default preflight, no Elmer execution and
  ElmerSolver unavailable is non-blocking.
- `smoke_release.sh`.
- Wheel smoke.
- `pytest`.
- `python -m build`.
- `make check`.
- Documented CLI examples.
- E2E workflow example.

Package contents audit and clean install matrix audit are intentionally
documented as after-build packaging checks: run
`python scripts/audit_package_contents.py` and
`OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`
after `python -m build` when evaluating PyPI/TestPyPI/v1.0 readiness.

## Safety Guarantees

- No upload.
- No automation tag creation.
- No automation GitHub Release creation.
- GitHub Release creation approval, when recorded, is manual maintainer action
  only and is not performed by quality gates.
- Automatic CI must not upload, publish, create tags/releases, or run optional
  solvers by default.
- No external solver by default.
- No solver execution in the open-source solver preflight.
- No Gmsh execution in the Gmsh optional validation pilot default preflight.
- The recorded Gmsh Level 3 report is optional manual evidence only and is not
  part of the default quality gate.
- No Meep execution in the Meep optional validation pilot default preflight.
- The recorded Meep Level 3 report is optional manual evidence only and is not
  part of the default quality gate.
- No MPB execution in the MPB optional validation pilot default preflight.
- The recorded MPB Level 3 report is optional manual evidence only, does not
  require MPB CLI, and is not part of the default quality gate.
- No Optiland execution in the Optiland optional validation pilot default
  preflight.
- The recorded Optiland Level 3 report is optional manual evidence only and is
  not part of the default quality gate.
- No Elmer execution in the Elmer optional validation pilot default preflight.
- Elmer remains Level 2 with Level-3-ready documentation until ElmerSolver is
  installed and an explicit opt-in validation run records a report. The
  2026-05-15 package-manager install attempt is recorded as deferred.
- No external LLM by default.
- No proprietary solver by default.
- No token is required for the default local quality gate.
- The rc9 approval status check records approved release draft preparation,
  approved version switch, and tag creation approval for manual maintainer
  action only. It does not approve automation tag creation, GitHub release
  creation, TestPyPI upload, PyPI publication, v1.0.0, or optional solver
  execution.

## When To Run

- Before release draft.
- Before tag creation.
- Before TestPyPI approval decision.
- After major docs, contract, schema, adapter, or workflow changes.
- Before changing release automation or CI workflow behavior.
- Before considering optional manual open-source solver validation.
- Before considering the Gmsh optional validation pilot with explicit opt-in.
- Before considering the MPB optional validation pilot with explicit opt-in.
- Before considering the Optiland optional validation pilot with explicit
  opt-in.
- Before considering the Elmer optional validation pilot with explicit opt-in.
