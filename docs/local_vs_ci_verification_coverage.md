# Local vs CI Verification Coverage

## Current State

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified

## Coverage Matrix

| Check | CI automatic | Manual local | Manual workflow | Default no solver? | Default no upload? | Release relevance |
| --- | --- | --- | --- | --- | --- | --- |
| pytest | yes, `ci.yml` | yes | `test.yml` | yes | yes | required |
| python -m build | yes, `ci.yml` | yes | `release-dry-run.yml` | yes | yes | required |
| make check | docs pieces in `docs.yml`; full command local | yes | no | yes | yes | required before release |
| quality gates | no full automatic wrapper | yes | no | yes | yes | required before release |
| packaging metadata audit | via quality gates/manual, not standalone CI | yes | no | yes | yes | pre-PyPI evidence |
| package contents audit | after local build | yes | no | yes | yes | pre-PyPI evidence |
| runtime environment audit | via quality gates/manual | yes | no | yes | yes | runtime evidence |
| clean install matrix | no automatic default | yes | no | yes | yes | pre-PyPI / pre-v1.0 evidence |
| API fixtures | local and smoke | yes | no | yes | yes | API drift evidence |
| API smoke | local smoke | yes | no | yes | yes | API readiness evidence |
| backend evidence invariants | backend smokes/manual | yes | no | yes | yes | governance evidence |
| frozen surface compatibility | backend smokes/manual | yes | no | yes | yes | v1.0 guard |
| API surface classification | backend smokes/manual | yes | no | yes | yes | contract drift guard |
| optional solver wrapper default no-execute | local/manual default wrapper | yes | no | yes | yes | solver boundary evidence |
| optional solver execution evidence | no | historical/manual opt-in only | no | n/a, explicit opt-in only | yes | smoke evidence only |
| frontend typecheck/build | not default backend CI | optional local frontend checks | no | yes | yes | separate frontend evidence |
| visual smoke | no | optional local Playwright visual smoke | no | yes | yes | frontend-only evidence |

Optional solver execution evidence is local/manual opt-in only. Default CI does not execute solvers. TestPyPI and PyPI publication are manual and separately approved; no CI path should publish by default.

## Current Recommendation

Keep CI claims scoped to the workflows that actually run. Use local verification
for clean install, package contents, full quality gates, and optional frontend
checks until explicit CI expansion is approved.

## Coverage Status Manifest

`validation/ci_coverage_status.json` records the current automatic CI lane,
local evidence, and deferred areas. Run
`python scripts/check_ci_coverage_status.py` to verify that ubuntu-latest /
Python 3.11 remains the automatic CI baseline, Windows remains deferred,
optional solver CI remains disabled, and upload/tag/release actions are not
default behavior.

The CI coverage decision matrix is `docs/ci_coverage_decision_matrix.md`.
