# CI Safety Policy

## Purpose

CI exists to catch regressions without turning review automation into release,
publication, solver execution, or tag-management automation.

## Automatic CI

Automatic CI may run tests, builds, smoke checks, docs checks, API fixture checks,
and compatibility guards. Automatic CI must not:

- upload TestPyPI or PyPI packages
- create or move git tags
- create or modify GitHub releases
- run optional solver benchmarks
- set `OSA_RUN_OPTIONAL_*_VALIDATION=1`
- call external LLM providers by default

## Manual Workflows

Manual workflows may exist for release dry-runs, deterministic benchmark reports,
TestPyPI Trusted Publishing, or historical prerelease helpers. They must require
explicit inputs or maintainer approval when they can affect publication or
release state.

Trusted Publishing workflows remain manual-only. TestPyPI and PyPI publication
are separately approved decisions and are not implied by passing CI.

## Failure Handling

GitHub Actions failures should be handled by fixing CI, tests, docs, or scripts.
Do not bypass gates by weakening no-upload, no-solver, no-tag, or no-release
boundaries.

Run `python scripts/audit_ci_workflows.py` before future PyPI or v1.0 decisions.

Run `python scripts/check_ci_coverage_status.py` to verify that the current
coverage status manifest still matches the intended rc9 decision: automatic
CI remains ubuntu-latest / Python 3.11, Windows remains deferred, optional
solver CI is not enabled, and no upload/tag/release action is default.

The CI coverage decision matrix, Python version support policy, platform
support policy, and CI matrix expansion plan are documentation gates only; they
do not expand the actual GitHub Actions matrix.
