# PyPI Publication Decision

## Current status

- PyPI published: no.
- TestPyPI uploaded: yes, for `0.9.0rc6.dev0`.
- TestPyPI upload for `0.9.0rc9.dev0`: not performed.
- Current public prerelease: `v0.9.0rc8`.
- Current main development version: `0.9.0rc9.dev0`.
- `v0.9.0rc8` GitHub prerelease has been created and verified.
- `v0.9.0rc9` tag has not been created.
- Package build smoke: passed for the RC line.
- Packaging gate: `docs/packaging_gate.md`.
- Validation gate: `docs/validation_gate.md`.
- TestPyPI dry-run gate doc: `docs/testpypi_dry_run_gate.md`.
- TestPyPI no-upload preflight script: `scripts/testpypi_preflight.sh`.
- One-command quality gate script: `scripts/run_quality_gates.sh`.
- CI/local quality parity: `docs/ci_quality_gate_parity.md`.
- Release dry-run operations: `docs/release_dry_run_operations.md`.
- Secrets and token hygiene: `docs/secrets_and_token_hygiene.md`.
- Maintainer operations checklist: `docs/maintainer_operations_checklist.md`.
- TestPyPI upload approval record:
  `docs/testpypi_upload_approval_v0.9.0rc6.dev0.md`.
- TestPyPI upload approval record for rc6:
  `docs/testpypi_upload_approval_v0.9.0rc6.md`.
- TestPyPI upload approval record for rc7:
  `docs/testpypi_upload_approval_v0.9.0rc7.md`.
- TestPyPI upload approval record for rc9 development:
  `docs/testpypi_upload_approval_v0.9.0rc9.dev0.md`.
- Latest TestPyPI upload attempt:
  `docs/testpypi_upload_attempt_v0.9.0rc6.dev0.md`.
- TestPyPI status:
  `docs/testpypi_status_v0.9.0rc6.dev0.md`.
- TestPyPI Trusted Publishing doc:
  `docs/testpypi_trusted_publishing.md`.
- TestPyPI Trusted Publishing workflow:
  `.github/workflows/testpypi-trusted-publish.yml`.
- TestPyPI Trusted Publishing workflow status: passed for 0.9.0rc6.dev0.
- PyPI publication readiness checklist:
  `docs/pypi_publication_readiness_checklist.md`.
- PyPI post-publication verification plan:
  `docs/pypi_post_publication_verification_plan.md`.
- v1.0 public contract freeze approved:
  `docs/v1_0_public_contract_freeze_status.md`.
- TestPyPI upload approval status for 0.9.0rc9.dev0: pending.
- TestPyPI upload authorized for rc9.dev0: no.
- Upload command authorized for 0.9.0rc9.dev0: no.
- Latest TestPyPI upload attempt result: failed with HTTP 403 Forbidden.
- TestPyPI clean install verification: passed.
- PyPI publication approval: not granted.
- v1.0 stability gate doc: `docs/v1_0_stability_gate.md`.

## Recommendation

Use TestPyPI before any PyPI release. TestPyPI upload is completed for
`0.9.0rc6.dev0` through the manual Trusted Publishing workflow, and clean
install verification passed. The earlier local token-based attempt failed with
HTTP 403 Forbidden and remains recorded as historical evidence. PyPI
publication remains prohibited without separate explicit maintainer approval.
Do not publish to PyPI from smoke scripts, workflow automation, or local release
engineering checks.

Current recommendation: do not publish PyPI yet. Continue v1.0 readiness
engineering and decide PyPI publication timing separately after reviewing the
approved public contract freeze package.

Dependency-index caveat: the successful TestPyPI verification installed runtime
dependencies from PyPI and installed `optical-spec-agent` from TestPyPI with
`--no-deps`, because TestPyPI contains an unrelated `FASTAPI` package that can
shadow the real `fastapi` dependency when TestPyPI is the primary index.

`scripts/testpypi_preflight.sh` is a local no-upload check. It builds artifacts,
runs `python -m twine check dist/*`, installs the wheel in a clean environment,
checks `optical_spec_agent.__version__`, and runs `optical-spec --help`. It does
not upload, publish, create tags, or create GitHub releases.

## Preconditions before any PyPI publication

- Explicit maintainer approval is recorded.
- The approval record changes from pending to granted for the intended package
  version.
- The decision record must include the phrase: explicit maintainer approval.
- `git status` is clean.
- Package version in `pyproject.toml` and `__version__` match.
- `scripts/smoke_release.sh` passes in a clean environment.
- Optional wheel install smoke passes with `OSA_SMOKE_VERIFY_WHEEL=1`.
- Wheel smoke remains local only and must not upload artifacts.
- `scripts/testpypi_preflight.sh` passes and prints `NO UPLOAD PERFORMED`.
- `pytest` passes.
- `python -m build` passes.
- `twine check dist/*` passes.
- Dist filenames match the candidate version.
- Release notes and post-release status docs are prepared.
- Token handling follows `docs/release_engineering_playbook.md` and
  `docs/secrets_and_token_hygiene.md`.
- No token is printed or committed.
- TestPyPI upload/install is evaluated first, unless maintainers explicitly
  waive it.
- `docs/pypi_publication_readiness_checklist.md` has been reviewed.
- `docs/pypi_post_publication_verification_plan.md` has been prepared.

## Rollback and yanking considerations

PyPI artifacts are immutable by version. If a broken artifact is published,
maintainers should generally publish a new patch/RC version rather than attempt
to reuse the same version. Yanking may reduce accidental installs but does not
remove the artifact from all caches.

## Explicit non-goals

- Do not publish automatically from `scripts/smoke_release.sh`.
- Do not publish automatically from GitHub release creation.
- Do not publish as part of default CI.
- Do not publish without separate approval.
- Do not publish automatically from release scripts.
- Do not upload from `scripts/testpypi_preflight.sh`.

## rc9 decision review

The rc9 PyPI decision review is `docs/rc9_pypi_publication_decision_review.md`.
It keeps PyPI deferred for the active `0.9.0rc9.dev0` development state.

- PyPI published: no
- PyPI publication approval: not granted
- TestPyPI upload for `0.9.0rc9.dev0`: not performed
- Upload command authorized for PyPI: no
- Current public prerelease: `v0.9.0rc8`
- Current main development version: `0.9.0rc9.dev0`

## v1.0 PyPI gate

Use `docs/v1_0_pypi_gate.md` before any v1.0 PyPI decision. The required
explicit approval phrase is:

`I approve PyPI publication for optical-spec-agent version <version>.`

Current recommendation remains: keep PyPI deferred.

## v1.0 Planning Review Decision

`docs/v1_0_planning_review_decision.md` keeps PyPI publication approval not
granted and TestPyPI upload approval not granted after the v1.0 planning
package review. `docs/rc9_next_track_decision.md` keeps the selected next track
on `0.9.0rc9.dev0` backend readiness engineering rather than PyPI, TestPyPI,
tag/release, release draft, or version-change work.

## rc9 packaging / dependency / license audit

The rc9 PyPI decision now includes a local-only package metadata and contents
review:

- Packaging metadata audit: `python scripts/audit_packaging_metadata.py`
- Package contents audit after build: `python scripts/audit_package_contents.py`
- Runtime environment audit: `python scripts/audit_runtime_environment.py`
- Clean install matrix audit after build:
  `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`
- Dependency boundary policy: `docs/dependency_boundary_policy.md`
- PyPI metadata readiness audit: `docs/pypi_metadata_readiness_audit.md`
- License and attribution audit: `docs/license_and_attribution_audit.md`
- Runtime compatibility matrix: `docs/runtime_compatibility_matrix.md`
- Clean install matrix: `docs/clean_install_matrix.md`

The current recommendation remains: keep PyPI deferred. No upload command is
authorized, and these audits do not create tags/releases, install frontend
dependencies by default, or run solvers.

## CI/platform decision evidence

The PyPI decision must also consider CI/platform evidence:

- CI/platform compatibility matrix: `docs/ci_platform_compatibility_matrix.md`
- Local-vs-CI verification coverage:
  `docs/local_vs_ci_verification_coverage.md`
- CI safety policy: `docs/ci_safety_policy.md`
- CI workflow audit: `python scripts/audit_ci_workflows.py`

Current automatic CI coverage is Linux/Python 3.11. Platform claims must not
exceed actual coverage. PyPI remains deferred, and CI passing does not authorize
TestPyPI/PyPI upload, tag creation, or GitHub release creation.
