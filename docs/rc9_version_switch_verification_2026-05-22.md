# rc9 Version Switch Verification - 2026-05-22

This is post-version-switch verification evidence, not tag, release, upload, or
publication approval.

## Version State

- Date: 2026-05-22
- Branch: main
- Source version: 0.9.0rc9.dev0
- Target version: 0.9.0rc9
- Approval record: `docs/rc9_version_switch_approval_2026-05-22.md`
- pyproject.toml version: 0.9.0rc9
- __version__: 0.9.0rc9

## Verification Commands

- `python3.11 scripts/check_rc9_release_approval_status.py --json`: passed
- `python3.11 -m pytest -q`: passed
- `python3.11 -m build`: passed
- `python3.11 scripts/audit_package_contents.py`: passed
- `python3.11 scripts/audit_packaging_metadata.py`: passed
- `python3.11 scripts/audit_runtime_environment.py`: passed
- `python3.11 scripts/check_ci_coverage_status.py`: passed
- `python3.11 scripts/audit_ci_workflows.py`: passed
- `python3.11 scripts/check_api_surface_classification.py`: passed
- `python3.11 scripts/check_v1_0_frozen_surface_compatibility.py`: passed
- `python3.11 scripts/check_backend_evidence_invariants.py`: passed
- `python3.11 scripts/audit_validation_claims.py`: passed
- `python3.11 scripts/evaluate_application_domain_benchmarks.py`: passed
- `python3.11 scripts/check_api_fixtures.py`: passed
- `PYTHON=python3.11 make check`: passed
- approval-gated readiness suite: 22 passed / 0 failed / 0 skipped

## Dist Artifact Names

Local build verified these names:

- `optical_spec_agent-0.9.0rc9-py3-none-any.whl`
- `optical_spec_agent-0.9.0rc9.tar.gz`

Dist artifacts are local verification artifacts only and are not committed. No
upload was performed.

## Safety Markers

- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG CREATED
- NO RELEASE CREATED

## Explicit Non-approvals

- tag creation approval: not approved
- GitHub release approval: not approved
- TestPyPI upload approval: not approved
- PyPI publication approval: not approved
- v1.0.0 release approval: not granted
- optional solver execution approval: not approved

## Boundary

Version switch is complete, but this does not authorize release, upload, tag
creation, GitHub release creation, solver execution, publication, or v1.0.0.

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
