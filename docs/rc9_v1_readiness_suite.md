# rc9 / v1.0 Readiness Suite

`scripts/run_rc9_v1_readiness_suite.sh` is the unified local runner for the
current rc9 and v1.0 readiness guard set. It keeps the individual checks as
the source of truth and runs them in a stable order for maintainer review.

## Purpose

- Provide one command for the current rc9/v1.0 readiness evidence set.
- Keep command ordering stable across release, PyPI, and v1.0 reviews.
- Produce a concise JSON report when `OSA_READINESS_SUITE_REPORT` is set.
- Make no release, upload, tag, solver, frontend, or v1.0 approval decision.

## What The Script Runs

The suite runs CI coverage/status checks, the rc9 release approval status gate,
CI workflow audit, runtime and packaging audits, API classification,
frozen-surface compatibility, backend evidence invariants, validation claim
audit, application domain benchmarks, sub-agent audit, optional solver wrapper
default no-execute, backend smoke scripts, API fixture checks, API smoke,
pytest, build, package contents audit, `make check`, and
`scripts/run_quality_gates.sh`.

## When To Use It

- Before considering a future v0.9.0rc9 release draft.
- Before a PyPI or TestPyPI decision review.
- Before a v1.0 planning or release-readiness discussion.
- After backend evidence, API governance, packaging, runtime, or CI policy
  changes.

## Options

- `OSA_READINESS_SUITE_SKIP_BUILD=1` skips `python -m build` and the package
  contents audit.
- `OSA_READINESS_SUITE_SKIP_PYTEST=1` skips the direct `python -m pytest` step.
- `OSA_READINESS_SUITE_REPORT=/tmp/osa-rc9-v1-readiness-suite.json` writes a
  JSON report with `checks`, `passed`, `failed`, `skipped`,
  `current_public_prerelease`, package/version state, and safety flags.

## What It Does Not Do

- It does not upload TestPyPI or PyPI.
- It does not create tags.
- It does not create or modify GitHub releases.
- It does not execute optional solvers by default.
- It does not set any optional solver execution approval environment variable.
- It does not run frontend visual smoke by default.
- It is not a release authorization.
- It is not a PyPI authorization.
- It is not v1.0 approval.

## Review Decision And Current Status

- Review decision: `docs/rc9_v1_readiness_suite_review_decision.md`
- Current go/no-go status: `docs/rc9_v1_go_no_go_current_status.md`
- No-skip run evidence: `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- JSON run report: `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- Approval-gated run evidence: `docs/rc9_v1_readiness_suite_with_approval_gate_run_2026-05-22.md`
- Approval-gated JSON report: `validation/readiness/rc9_v1_readiness_suite_with_approval_gate_2026-05-22.json`
- Post-version-switch verification: `docs/rc9_version_switch_verification_2026-05-22.md`
- Post-version-switch JSON report: `validation/readiness/rc9_v1_readiness_suite_post_version_switch_2026-05-22.json`
- Release-draft approval verification: `docs/rc9_release_draft_approval_verification_2026-05-22.md`
- Release-draft approval JSON report: `validation/readiness/rc9_v1_readiness_suite_release_draft_approval_2026-05-22.json`
- Tag creation approval: `docs/rc9_tag_creation_approval_2026-05-22.md`
- Manual tag creation packet: `docs/rc9_manual_tag_creation_packet.md`
- Tag creation verification: `docs/rc9_tag_creation_verification_2026-05-22.md`
- Post-tag readiness run: `docs/rc9_v1_readiness_suite_post_tag_run_2026-05-22.md`
- Post-tag JSON report: `validation/readiness/rc9_v1_readiness_suite_post_tag_2026-05-22.json`
- GitHub Release verification: `docs/rc9_github_release_verification_2026-05-22.md`
- Manual GitHub Release body correction packet: `docs/rc9_manual_github_release_body_correction_packet.md`
- Post-GitHub-release readiness run: `docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`
- Post-GitHub-release JSON report: `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`
- Approval status manifest: `validation/rc9_release_approval_status.json`
- Approval status checker: `scripts/check_rc9_release_approval_status.py`

The review decision accepts the suite as preflight evidence input only. A
passing suite is necessary review input, not sufficient release approval. rc9
release draft preparation is approved and recorded. Tag creation approval was
recorded for manual maintainer action only, and the `v0.9.0rc9` tag was
manually created and verified by the maintainer. Codex / automation did not
create or push the tag. GitHub Release creation approval was recorded for
manual maintainer action only, and the `v0.9.0rc9` GitHub Release was manually
created and verified by the maintainer as a prerelease. TestPyPI upload
approval, PyPI publication approval, version switch to `1.0.0`, and `v1.0.0`
release approval remain not granted.
The tag was manually created and verified by the maintainer; automation tag
creation remains disallowed.
The rc9 version switch to `0.9.0rc9` is approved and performed.
Tag creation approval is recorded for manual maintainer action only.
GitHub Release creation approval is recorded for manual maintainer action only;
automation GitHub Release creation/modification remains disallowed. GitHub
Release body correction is manual-only.

The 2026-05-22 no-skip readiness suite run is available as evidence. This run
does not authorize release, upload, tag/release creation, solver execution,
publication, or version change.
Current suite runs include the rc9 release approval status gate and are
expected to report 22 checks passed when all current gates pass. The archived
2026-05-22 run remains historical evidence with 21 checks passed.

The approval-gated 2026-05-22 readiness suite run is available as current
22-check evidence. The post-version-switch readiness suite run is also
available as 22-check evidence. These runs do not authorize automation tag
creation, automation GitHub Release creation/modification, TestPyPI upload, PyPI
publication, solver execution, or v1.0.0.
The release-draft approval readiness suite run is available as 22-check
evidence. It records the approved release draft preparation scope only and does
not authorize automation tag creation, automation GitHub Release creation/modification, TestPyPI
upload, PyPI publication, solver execution, or v1.0.0.
The post-tag readiness suite run is available as 22-check evidence. It records
that the tag exists from manual maintainer action and does not authorize
automation GitHub Release creation/modification, TestPyPI upload, PyPI publication, solver
execution, or v1.0.0.
The GitHub-release approval readiness suite run is available as 22-check
evidence. It records GitHub Release approval for manual maintainer action only
and does not create or modify the GitHub Release.
The post-GitHub-release readiness suite run is available as 22-check evidence.
It records manual GitHub Release verification and does not authorize automation
GitHub Release creation/modification, TestPyPI upload, PyPI publication, solver
execution, or v1.0.0.
The post-GitHub-release run record is
`docs/rc9_v1_readiness_suite_post_github_release_run_2026-05-22.md`. It records
that the GitHub Release exists from manual maintainer action and that release
body correction remains manual-only.

## Expected Success Markers

- `RC9 V1 READINESS SUITE PASSED`
- `NO SOLVER EXECUTION PERFORMED`
- `NO UPLOAD PERFORMED`
- `NO AUTOMATION TAG CREATED` for post-tag evidence
- `TAG EXISTS FROM MANUAL MAINTAINER ACTION` for post-tag evidence
- `NO RELEASE CREATED` in checks that perform no release action
- `NO AUTOMATION RELEASE CREATED` for post-GitHub-release evidence
- `GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION` for post-GitHub-release evidence
