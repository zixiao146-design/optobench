# v1.0 PyPI Gate

This gate records the PyPI decision needed before `v1.0.0`. It does not approve
any upload command.

## Current PyPI Status

- PyPI published: no
- PyPI publication approval: not granted
- TestPyPI status: only 0.9.0rc6.dev0 verified
- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0

## PyPI Release Options

1. Continue GitHub-only distribution.
2. Publish latest release candidate to TestPyPI only.
3. Publish a pre-release to PyPI.
4. Publish PyPI only after `v1.0.0` approval.

## Risks

- PyPI package versions are permanent public artifacts.
- Metadata mistakes require a new version.
- PyPI can imply greater maturity to users.
- PyPI publication does not imply production-grade validation.
- PyPI publication does not imply formal convergence proof or optical
  correctness.

## Required Explicit Approval Phrase

`I approve PyPI publication for optical-spec-agent version <version>.`

## Current Recommendation

Keep PyPI deferred. No TestPyPI upload and no PyPI upload are authorized by this
gate.

## Planning Review Decision

`docs/v1_0_planning_review_decision.md` confirms that PyPI publication approval
is not granted and TestPyPI upload approval is not granted. The rc9 next-track
decision in `docs/rc9_next_track_decision.md` also leaves PyPI and TestPyPI not
selected while `0.9.0rc9.dev0` backend readiness engineering continues.

## Packaging metadata readiness

The v1.0 PyPI gate must include the rc9 packaging audit package before any
publication decision:

- `docs/dependency_boundary_policy.md`
- `docs/pypi_metadata_readiness_audit.md`
- `docs/license_and_attribution_audit.md`
- `docs/runtime_compatibility_matrix.md`
- `docs/clean_install_matrix.md`
- `python scripts/audit_packaging_metadata.py`
- `python scripts/audit_runtime_environment.py`
- `python scripts/audit_package_contents.py` after `python -m build`
- `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`
  after `python -m build`

Keep PyPI deferred. No upload command is authorized, and PyPI publication does
not imply production-grade validation.

PyPI publication does not imply solver availability.

## CI/platform compatibility gate

Before any v1.0 PyPI decision, review:

- `docs/ci_platform_compatibility_matrix.md`
- `docs/local_vs_ci_verification_coverage.md`
- `docs/ci_safety_policy.md`
- `python scripts/audit_ci_workflows.py`

Automatic CI coverage is Linux/Python 3.11. Platform claims must stay limited to
actual CI/local evidence. Passing CI does not authorize TestPyPI upload, PyPI
publication, tag creation, GitHub release creation, or optional solver
execution.

## Unified readiness suite decision

`docs/rc9_v1_readiness_suite_review_decision.md` accepts the unified suite as
preflight evidence input only. `docs/rc9_v1_go_no_go_current_status.md` keeps
TestPyPI upload and PyPI publication not approved. A passing readiness suite
does not authorize any upload command.
