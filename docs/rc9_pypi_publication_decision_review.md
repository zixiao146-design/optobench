# rc9 PyPI Publication Decision Review

This review records why PyPI remains deferred for the post-version-switch
`0.9.0rc9` package state. It is not an upload approval record.

## Current status

- PyPI published: no
- PyPI approval: not granted
- TestPyPI only 0.9.0rc6.dev0 verified
- Current package version: 0.9.0rc9
- Current public prerelease: v0.9.0rc8
- v0.9.0rc9 tag: manually created and verified by maintainer
- v0.9.0rc9 tag creation approval: granted for manual maintainer action only
- automation tag creation: not allowed by project policy
- v1.0.0 tag: not created
- Upload command authorized for PyPI: no
- Upload command authorized for TestPyPI: no

## Reasons to keep PyPI deferred

- The package is still pre-1.0.
- Backend scope has evolved quickly across rc7, rc8, and rc9 development.
- PyPI publication is permanent per version and cannot be treated as a scratch
  channel.
- Release distribution is currently GitHub prerelease only.
- PyPI publication must not imply production-grade validation.
- PyPI publication must not imply formal convergence proof or optical
  correctness.

## Reasons PyPI may be reconsidered

- v1.0 public contract freeze is approved for the documented surface.
- Release engineering, smoke checks, build checks, and quality gates are mature.
- TestPyPI Trusted Publishing was previously verified for 0.9.0rc6.dev0.
- Backend evidence is more mature after rc8.
- Optional solver evidence is documented with explicit preview and smoke
  boundaries.

## Required explicit decision paths

- GitHub-only continue: keep using GitHub prereleases and no PyPI upload.
- TestPyPI latest preflight/upload: requires explicit approval for the selected
  version and must not imply PyPI approval.
- PyPI pre-release publication: requires explicit PyPI approval and conservative
  release notes.
- PyPI stable only after v1.0.0 approval: requires v1.0.0 release approval,
  final versioning, release notes, and final verification.

## Current recommendation

Keep PyPI deferred. No upload command is authorized. Revisit this decision only
after a separate rc9/v1.0 decision review.

## v1.0 PyPI gate

The v1.0-specific PyPI gate is `docs/v1_0_pypi_gate.md`. It keeps PyPI
publication separate from `v1.0.0` release approval and records the required
approval phrase:

`I approve PyPI publication for optical-spec-agent version <version>.`

Current recommendation remains: keep PyPI deferred and authorize no upload
command.

## Packaging metadata / contents review

The rc9 publication decision review now requires the packaging metadata audit
and package contents audit before any future upload discussion:

- `python scripts/audit_packaging_metadata.py`
- `python scripts/audit_runtime_environment.py`
- `python -m build`
- `python scripts/audit_package_contents.py`
- `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`

The supporting docs are `docs/dependency_boundary_policy.md`,
`docs/pypi_metadata_readiness_audit.md`,
`docs/license_and_attribution_audit.md`,
`docs/runtime_compatibility_matrix.md`, and `docs/clean_install_matrix.md`.
These checks confirm that default
dependencies do not include external solvers, proprietary solvers, external
LLM providers, or frontend packages.

The default dependencies do not include external solvers. PyPI remains deferred
and no upload command is authorized.

## CI/platform evidence

Before any PyPI reconsideration, review:

- `docs/ci_platform_compatibility_matrix.md`
- `docs/local_vs_ci_verification_coverage.md`
- `docs/ci_safety_policy.md`
- `python scripts/audit_ci_workflows.py`

Current automatic CI coverage is Linux/Python 3.11. macOS coverage is local
maintainer evidence, and Windows coverage is not currently covered. CI passing
does not authorize upload, automation tag creation, release creation, or
optional solver execution.

## Unified readiness review input

Use `scripts/run_rc9_v1_readiness_suite.sh` and
`docs/rc9_v1_readiness_evidence_index.md` before any future PyPI decision. The
go/no-go review template is `docs/rc9_v1_go_no_go_review_template.md`.
The current suite review decision is
`docs/rc9_v1_readiness_suite_review_decision.md`, and the current go/no-go
status is `docs/rc9_v1_go_no_go_current_status.md`.

The unified suite does not authorize TestPyPI upload, PyPI publication,
automation tag/release creation, solver execution, or `v1.0.0`.
The 2026-05-22 no-skip readiness suite run is available as evidence, but it
does not authorize TestPyPI upload, PyPI publication, automation tag/release creation,
solver execution, publication, or version change.

The v0.9.0rc9 release notes draft, GitHub release draft text, and
`docs/rc9_release_draft_decision_packet.md` are available under the approved
release draft preparation scope only. They do not authorize further version
change, automation tag creation, automation GitHub Release creation, TestPyPI upload, PyPI
publication, solver execution, or v1.0.0.
The rc9 release-draft approval review records approved release draft
preparation in `docs/rc9_release_draft_approval_review.md`, and
`docs/rc9_version_switch_preflight_checklist.md` records the completed
approved version switch trail. Tag creation approval is recorded for manual
maintainer action only in `docs/rc9_tag_creation_approval_2026-05-22.md`, with
manual commands in `docs/rc9_manual_tag_creation_packet.md`; automation must
not create or push the tag. None of these documents authorizes GitHub release
creation, TestPyPI upload, PyPI publication, solver execution, or v1.0.0.
