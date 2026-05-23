# PyPI Publication Readiness Checklist

## Current status

- TestPyPI uploaded: yes
- TestPyPI version: 0.9.0rc6.dev0
- TestPyPI upload for 0.9.0rc9: not performed
- Clean install from TestPyPI: passed
- PyPI published: no
- PyPI publication approval: not granted
- Upload command authorized for PyPI: no
- GitHub tag/release for v0.9.0rc7: not created
- v1.0 public contract freeze: approved
- v1.0 public contract freeze status:
  `docs/v1_0_public_contract_freeze_status.md`
- v1.0 PyPI decision gate:
  `docs/v1_0_pypi_decision_gate.md`
- v1.0.0 release criteria:
  `docs/v1_0_release_criteria.md`

## Required before PyPI publication

- Explicit maintainer approval is recorded for the exact version.
- Final version is chosen and matches `pyproject.toml` and `__version__`.
- Version has not previously been uploaded to PyPI.
- Quality gates passed.
- GitHub Actions CI passed.
- `python -m build` passed.
- `python -m twine check dist/*` passed.
- TestPyPI verified or an explicit skip is recorded.
- README and package metadata reviewed.
- Release notes reviewed.
- Validation claims reviewed and kept conservative.
- Yanking policy reviewed.
- Post-publication verification plan prepared.
- v1.0 PyPI decision gate reviewed.

## PyPI publication risks

- Package name claim is permanent once published.
- File/version uploads cannot be freely overwritten.
- Bad metadata may require a new version.
- PyPI yanking is possible but not the same as deletion.
- Production claims must remain conservative.
- Dependency resolution differs from TestPyPI.

## Recommended path

- Do not publish PyPI yet.
- Continue v1.0 readiness engineering.
- Prepare PyPI only after a separate explicit publication decision.
- Keep PyPI publication separate from v1.0.0 planning unless the maintainer
  explicitly approves a combined path.

This checklist does not authorize PyPI publication, tag creation, GitHub release
creation, TestPyPI re-upload, production-grade physical validation claims, or
formal convergence proof claims.

## rc9 PyPI review

Use `docs/rc9_pypi_publication_decision_review.md` before any post-rc8 PyPI
decision. Current recommendation: keep PyPI deferred.

- Upload command authorized for PyPI: no
- TestPyPI upload for `0.9.0rc9`: not performed
- Current public prerelease: `v0.9.0rc8`
- Current package version: `0.9.0rc9`
- Version switch from `0.9.0rc9.dev0` to `0.9.0rc9`: approved and performed

## v1.0 PyPI gate

Before any v1.0 publication decision, review `docs/v1_0_pypi_gate.md`,
`docs/v1_0_planning_package.md`, and
`docs/v1_0_maintainer_approval_checklist.md`. PyPI and TestPyPI remain
separate explicit decisions, and no upload command is authorized here.

## rc9 packaging metadata audit

Before any future PyPI or TestPyPI decision, run the local-only packaging
metadata audit:

- `python scripts/audit_packaging_metadata.py`
- `python scripts/audit_runtime_environment.py`
- `python -m build`
- `python scripts/audit_package_contents.py`
- `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`

The dependency boundary policy is `docs/dependency_boundary_policy.md`, the
PyPI metadata readiness audit is `docs/pypi_metadata_readiness_audit.md`, and
the license/attribution audit is `docs/license_and_attribution_audit.md`.
Runtime compatibility is documented in `docs/runtime_compatibility_matrix.md`,
and clean install expectations are documented in `docs/clean_install_matrix.md`.
Package contents audit must run after a local build. clean install matrix audit must run after a local build.
These checks do not upload, publish, create tags/releases, run solvers, install
frontend dependencies by default, or authorize any upload command.

## CI and platform coverage before PyPI

Before any PyPI decision, also review:

- `docs/ci_platform_compatibility_matrix.md`
- `docs/local_vs_ci_verification_coverage.md`
- `docs/ci_safety_policy.md`
- `docs/ci_coverage_decision_matrix.md`
- `docs/python_version_support_policy.md`
- `docs/platform_support_policy.md`
- `docs/ci_matrix_expansion_plan.md`
- `validation/ci_coverage_status.json`
- `python scripts/audit_ci_workflows.py`
- `python scripts/check_ci_coverage_status.py`

Current automatic GitHub Actions coverage is Linux/Python 3.11. Windows coverage
is not currently covered, and macOS coverage is maintainer local evidence. CI
must not upload, publish, create tags/releases, or run optional solvers by
default. Current recommendation: do not expand the CI matrix before a separate
maintainer approval; do not infer platform support beyond recorded evidence.

## Unified readiness suite before publication decisions

Before any future TestPyPI or PyPI publication decision, review:

- `scripts/run_rc9_v1_readiness_suite.sh`
- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_go_no_go_review_template.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/release_notes_v0.9.0rc9.md`
- `docs/github_release_draft_v0.9.0rc9.md`
- `docs/rc9_release_draft_decision_packet.md`
- `docs/rc9_release_draft_approval_2026-05-22.md`
- `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- `docs/rc9_tag_creation_approval_2026-05-22.md`
- `docs/rc9_manual_tag_creation_packet.md`
- `docs/rc9_github_release_creation_approval_2026-05-22.md`
- `docs/rc9_manual_github_release_creation_packet.md`
- `docs/rc9_github_release_preflight_verification_2026-05-22.md`
- `docs/rc9_github_release_verification_2026-05-22.md`
- `docs/rc9_manual_github_release_body_correction_packet.md`
- `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`

The suite can provide a single readiness summary, but no upload command is authorized by the suite, by the evidence index, or by the go/no-go template.
The suite review decision accepts the suite as preflight evidence input only;
a passing suite is necessary review input, not sufficient PyPI, TestPyPI, release, tag, or version approval.
The v0.9.0rc9 release notes draft and GitHub release draft are prepared under
the approved release draft preparation scope only. Draft materials and the
release-draft approval record do not authorize automation tag creation, GitHub
Release creation by automation, TestPyPI upload, PyPI publication, solver
execution, or v1.0.0. Tag creation and GitHub Release creation approvals are
recorded for manual maintainer action only and do not authorize any upload.
The `v0.9.0rc9` tag was manually created and verified by the maintainer, but
this does not authorize TestPyPI upload, PyPI publication, optional solver
execution, or v1.0.0. GitHub Release creation was approved for manual
maintainer action only and the maintainer manually created and verified the
`v0.9.0rc9` GitHub Release as a prerelease; this still does not authorize
TestPyPI or PyPI. The current GitHub Release body correction is manual-only.
Post-tag and post-GitHub-release evidence is recorded
in `docs/rc9_tag_creation_verification_2026-05-22.md`,
`docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`, and
`validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`, plus
`docs/rc9_github_release_verification_2026-05-22.md` and
`docs/rc9_manual_github_release_body_correction_packet.md`.
