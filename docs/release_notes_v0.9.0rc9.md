# v0.9.0rc9 Release Notes Draft

This is a release notes draft for future maintainer review. It is preparation
only and does not approve a release, upload, tag, GitHub release, publication,
solver execution, or version change.

## Current Status

- v0.9.0rc9 release draft approval: not granted
- v0.9.0rc9 tag: not created
- GitHub release: not created
- TestPyPI upload: not approved / not performed
- PyPI publication: not approved / not published
- version switch from 0.9.0rc9.dev0 to 0.9.0rc9: not approved
- v1.0.0 release approval: not granted

## Summary

rc9 consolidates the readiness-governance layer after rc8. The unified rc9/v1
readiness suite exists, the suite review decision exists, and the no-skip suite
run evidence exists with a recorded result of 21 passed / 0 failed / 0 skipped.

Backend evidence, API governance, packaging/runtime audits, CI safety,
frozen-surface compatibility, validation claim audit, application benchmarks,
and no-default solver/upload/tag boundaries are grouped for maintainer review.
This draft does not change the current main development version
`0.9.0rc9.dev0`.

## Highlights

- Unified rc9/v1 readiness suite.
- Readiness evidence index.
- Go/no-go review template.
- Readiness suite review decision.
- Current go/no-go status.
- No-skip suite run evidence from 2026-05-22.
- Backend evidence invariants.
- API governance and frozen-surface compatibility.
- Packaging, runtime, and CI safety audits.
- Application domain benchmarks: 19 pass / 0 warn / 0 fail.
- Optional solver evidence remains documented but non-default.
- PyPI, TestPyPI, tag, release, and version decisions remain separate.
- The rc9 release-draft approval review remains pending maintainer approval.
- The version-switch preflight checklist is prepared for a future approved task
  only.

## Verification

- Full readiness suite: 21 passed / 0 failed / 0 skipped.
- Full pytest: 1005 passed, 4 warnings.
- `python3.11 -m build`: passed.
- Package, metadata, runtime, CI, API, and backend evidence audits: passed.
- `PYTHON=python3.11 make check`: passed after this draft note exists.
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG CREATED
- NO RELEASE CREATED

## Dist Artifacts

Final v0.9.0rc9 dist artifact names remain pending until the version switch
from 0.9.0rc9.dev0 to 0.9.0rc9 is separately approved and performed.

## Scope Limitations

- No PyPI publish.
- No TestPyPI upload.
- No tag creation.
- No GitHub release creation.
- No production-grade physical validation.
- No production-grade solver validation.
- No formal convergence proof.
- No optical correctness claim.
- External solvers are not run by default.
- External LLMs are not called by default.
- Proprietary solvers are not default dependencies.
- Optional solver evidence is smoke/preflight evidence only.

## Related Evidence

- `docs/rc9_v1_readiness_suite.md`
- `docs/rc9_v1_readiness_evidence_index.md`
- `docs/rc9_v1_readiness_suite_review_decision.md`
- `docs/rc9_v1_go_no_go_current_status.md`
- `docs/rc9_v1_readiness_suite_run_2026-05-22.md`
- `validation/readiness/rc9_v1_readiness_suite_2026-05-22.json`
- `docs/release_readiness_v0.9.0rc9.md`
- `docs/rc9_release_strategy.md`
- `docs/rc9_release_draft_approval_review.md`
- `docs/rc9_version_switch_preflight_checklist.md`
- `docs/v1_0_final_blocker_register.md`
- `docs/rc9_pypi_publication_decision_review.md`
