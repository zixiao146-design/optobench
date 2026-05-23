# rc9 / v1.0 Readiness Suite

`scripts/run_rc9_v1_readiness_suite.sh` 是当前 rc9 与 v1.0 readiness guard
集合的统一本地 runner。各个独立检查仍然是 source of truth；该脚本只负责按稳定
顺序调用，并为维护者生成摘要。

## Purpose

- 用一个命令运行当前 rc9/v1.0 readiness evidence set。
- 在 release、PyPI 和 v1.0 review 中保持 command ordering 稳定。
- 设置 `OSA_READINESS_SUITE_REPORT` 时生成简洁 JSON report。
- 不做 release、upload、tag、solver、frontend 或 v1.0 approval 决策。

## What The Script Runs

套件会运行 CI coverage/status checks、rc9 release approval status gate、CI
workflow audit、runtime 和 packaging audits、API classification、
frozen-surface compatibility、backend evidence invariants、validation claim
audit、application domain benchmarks、sub-agent audit、optional solver wrapper
default no-execute、backend smoke scripts、API fixture checks、API smoke、
pytest、build、package contents audit、`make check` 和
`scripts/run_quality_gates.sh`。

## When To Use It

- 未来考虑 v0.9.0rc9 release draft 前。
- PyPI 或 TestPyPI decision review 前。
- v1.0 planning 或 release-readiness discussion 前。
- backend evidence、API governance、packaging、runtime 或 CI policy 变更后。

## Options

- `OSA_READINESS_SUITE_SKIP_BUILD=1` skips `python -m build` and package
  contents audit.
- `OSA_READINESS_SUITE_SKIP_PYTEST=1` skips direct `python -m pytest`.
- `OSA_READINESS_SUITE_REPORT=/tmp/osa-rc9-v1-readiness-suite.json` writes a
  JSON report with `checks`, `passed`, `failed`, `skipped`,
  `current_public_prerelease`, `main_development_version`, and safety flags.

## What It Does Not Do

- 不上传 TestPyPI 或 PyPI。
- 不创建 tags。
- 不创建或修改 GitHub releases。
- 默认不执行 optional solvers。
- 不设置任何 optional solver execution approval environment variable。
- 默认不运行 frontend visual smoke。
- 不是 release authorization。
- 不是 PyPI authorization。
- 不是 v1.0 approval。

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
- Post-GitHub-release JSON report: `validation/readiness/rc9_v1_readiness_suite_post_github_release_2026-05-22.json`
- Approval status manifest: `validation/rc9_release_approval_status.json`
- Approval status checker: `scripts/check_rc9_release_approval_status.py`

该 review decision 只接受 suite 作为 preflight evidence input。suite 通过是必要
review input，不是充分的 release approval。rc9 release draft preparation 已
approved and recorded；tag creation approval 仅记录为 manual maintainer action，
且 `v0.9.0rc9` tag 已由 maintainer 手动创建并验证。Codex / automation did
not create or push the tag；TestPyPI upload approval、PyPI publication
approval、GitHub release approval、version switch to `1.0.0` 和 `v1.0.0`
release approval 仍然 not granted。GitHub Release 已由 maintainer 手动创建并
验证为 prerelease；Codex / automation 没有创建或修改该 release，body correction
packet 仅供 maintainer 手动使用。

2026-05-22 no-skip readiness suite run 已作为 evidence 记录。该 run 不授权
release、upload、tag/release creation、solver execution、publication 或 version
change。
当前 suite run 包含 rc9 release approval status gate，全部通过时预期为 22
checks passed；archived 2026-05-22 run 保持为 21-check 历史 evidence。
Release-draft approval readiness suite run 作为 22-check evidence 记录；它只
记录 release draft preparation approval scope，不授权 automation tag creation、
automation GitHub Release creation、TestPyPI upload、PyPI publication、solver
execution 或 v1.0.0。
Post-tag readiness suite run 作为 22-check evidence 记录；它只记录 tag exists
from manual maintainer action，不授权 automation GitHub Release creation、
TestPyPI upload、PyPI publication、solver execution 或 v1.0.0。
GitHub-release approval readiness suite run 作为 22-check evidence 记录；它只
记录 GitHub Release approval for manual maintainer action，不创建或修改
GitHub Release。Post-GitHub-release readiness suite run 作为 22-check evidence
记录；它记录 manual GitHub Release verification，不授权 automation GitHub
Release creation/modification、TestPyPI upload、PyPI publication、solver
execution 或 v1.0.0。

## Expected Success Markers

- `RC9 V1 READINESS SUITE PASSED`
- `NO SOLVER EXECUTION PERFORMED`
- `NO UPLOAD PERFORMED`
- `NO AUTOMATION TAG CREATED` for post-tag evidence
- `TAG EXISTS FROM MANUAL MAINTAINER ACTION` for post-tag evidence
- `NO RELEASE CREATED` in checks that perform no release action
- `NO AUTOMATION RELEASE CREATED` for post-GitHub-release evidence
- `GITHUB RELEASE EXISTS FROM MANUAL MAINTAINER ACTION` for post-GitHub-release evidence
