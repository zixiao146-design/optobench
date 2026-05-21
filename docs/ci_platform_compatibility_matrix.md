# CI and Platform Compatibility Matrix

## Current Package State

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0 tag: not created

## CI Workflow Inventory

| Workflow | Trigger | Current purpose | Publication behavior |
| --- | --- | --- | --- |
| ci.yml | push / pull_request | default tests, build, CLI examples | no upload, no tag, no release |
| docs.yml | pull_request / workflow_dispatch | docs, CLI surface, artifact contracts | no upload, no tag, no release |
| test.yml | workflow_dispatch | extended tests and deterministic benchmark reports | artifact upload only, no package publication |
| benchmarks.yml | workflow_dispatch | deterministic benchmark reports | artifact upload only, no package publication |
| release-dry-run.yml | workflow_dispatch | local-style release dry run and twine check | no upload, no tag, no release |
| testpypi-trusted-publish.yml | workflow_dispatch with explicit input | TestPyPI Trusted Publishing path | manual only, not approved for rc9.dev0 |
| create-prerelease.yml | workflow_dispatch with explicit input | historical v0.9.0rc1 prerelease helper | manual historical helper only |

## Platform Coverage

| Platform | CI coverage | Local/manual coverage | Current claim |
| --- | --- | --- | --- |
| Linux | yes, `ubuntu-latest` | release smoke and quality gates can run locally | covered by default CI |
| macOS | not currently automatic | maintainer local checks run on macOS | local/manual coverage only |
| Windows | not currently automatic | not currently recorded | deferred / not currently covered |

Platform claims must not exceed actual coverage. Current automatic CI coverage is
Linux-focused; macOS evidence is local maintainer evidence; Windows coverage is
not currently claimed.

## Python Version Coverage

| Source | Version coverage |
| --- | --- |
| `pyproject.toml` source of truth | `requires-python >=3.11` |
| GitHub Actions CI | Python 3.11 |
| Local clean install / runtime audits | current maintainer Python, recorded by scripts |
| Optional solver profiles | separate solver Python profiles, not default install |

Do not overclaim untested Python versions. `requires-python` records the install
floor; CI and local evidence record the versions actually exercised.

## Default No-solver / No-upload Boundaries

- CI must not execute optional solvers by default.
- CI must not set any `OSA_RUN_OPTIONAL_*_VALIDATION=1` variable by default.
- CI must not upload TestPyPI or PyPI by default.
- CI must not create tags or GitHub releases by default.
- Trusted Publishing and prerelease workflows remain manual and separately approved.

## Current Gaps

- Windows coverage is absent and deferred.
- Broader Python matrix coverage is absent; Python 3.11 is the current automatic CI version.
- Latest TestPyPI upload for 0.9.0rc9.dev0 is not approved or performed.
- PyPI remains unpublished.
- External solver CI is not default and remains manual/approval-gated.

Run `python scripts/audit_ci_workflows.py` to verify these workflow safety
boundaries locally.

## CI Coverage Decision Package

The rc9 CI coverage decision package records that the project should not expand
the actual GitHub Actions matrix without explicit approval:

- CI coverage decision matrix: `docs/ci_coverage_decision_matrix.md`
- Python version support policy: `docs/python_version_support_policy.md`
- Platform support policy: `docs/platform_support_policy.md`
- CI matrix expansion plan: `docs/ci_matrix_expansion_plan.md`
- CI coverage status manifest: `validation/ci_coverage_status.json`
- CI coverage status checker: `python scripts/check_ci_coverage_status.py`

Current recommendation: keep automatic CI at Linux/Python 3.11, keep macOS as
local maintainer evidence, keep Windows deferred / not currently covered, do
not add optional solver CI, and do not add TestPyPI/PyPI publishing behavior to
automatic CI.
