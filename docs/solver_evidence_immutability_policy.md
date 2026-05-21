# Solver Evidence Immutability Policy

Current public prerelease: v0.9.0rc8.
Current main development version: `0.9.0rc9.dev0`.

Optional solver evidence records are historical facts. They document exactly
which solver was approved, which environment was used, what was executed, what
artifacts were observed, and what claims were explicitly not made.

## Historical Records

The recorded Gmsh, Optiland, Meep, and MPB micro-benchmark evidence should not
be edited to change execution status, pass/fail status, review status, or
accepted evidence type. Typo and factual corrections are allowed only when the
correction preserves the historical decision and explains the factual basis.

## Status Changes

- Do not change executed/passed/reviewed/accepted status without a new review record.
- Do not change `execution_authorized` from false to true in historical
  records.
- Do not mark any future rerun as covered by an old approval record.
- Reruns require a new solver-specific approval record.
- Reruns require a new evidence record.
- Reruns require a new review decision.

## Elmer Protection

Elmer remains deferred and is not Level 3. Do not mark Elmer Level 3 without an actual validation path, maintainable install route, approval record, execution record, evidence record, and review decision.

## Default Execution Boundary

Default tests, smoke scripts, release checks, quality gates, and API fixtures must not execute solvers. Optional solver execution must remain explicit, manual, and opt-in.

## Non-claims

Solver evidence does not establish production-grade physical validation, production-grade solver validation, production-grade FDTD validation, production-grade MPB validation, production band-structure validation, formal convergence proof, or optical correctness.
