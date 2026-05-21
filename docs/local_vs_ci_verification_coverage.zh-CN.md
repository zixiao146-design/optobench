# 本地与 CI 验证覆盖

## 当前状态

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified

## 覆盖矩阵

| Check | CI automatic | Manual local | Manual workflow | Default no solver? | Default no upload? | Release relevance |
| --- | --- | --- | --- | --- | --- | --- |
| pytest | yes, `ci.yml` | yes | `test.yml` | yes | yes | required |
| python -m build | yes, `ci.yml` | yes | `release-dry-run.yml` | yes | yes | required |
| make check | `docs.yml` 覆盖部分 docs/CLI/artifact；完整命令本地 | yes | no | yes | yes | release 前 required |
| quality gates | 非完整 automatic wrapper | yes | no | yes | yes | release 前 required |
| packaging metadata audit | 通过 quality gates/manual，不是 standalone CI | yes | no | yes | yes | pre-PyPI evidence |
| package contents audit | local build 后运行 | yes | no | yes | yes | pre-PyPI evidence |
| runtime environment audit | 通过 quality gates/manual | yes | no | yes | yes | runtime evidence |
| clean install matrix | 默认 CI 不自动跑 | yes | no | yes | yes | pre-PyPI / pre-v1.0 evidence |
| API fixtures | local and smoke | yes | no | yes | yes | API drift evidence |
| API smoke | local smoke | yes | no | yes | yes | API readiness evidence |
| backend evidence invariants | backend smokes/manual | yes | no | yes | yes | governance evidence |
| frozen surface compatibility | backend smokes/manual | yes | no | yes | yes | v1.0 guard |
| API surface classification | backend smokes/manual | yes | no | yes | yes | contract drift guard |
| optional solver wrapper default no-execute | local/manual default wrapper | yes | no | yes | yes | solver boundary evidence |
| optional solver execution evidence | no | historical/manual opt-in only | no | n/a, explicit opt-in only | yes | smoke evidence only |
| frontend typecheck/build | 不是默认 backend CI | optional local frontend checks | no | yes | yes | separate frontend evidence |
| visual smoke | no | optional local Playwright visual smoke | no | yes | yes | frontend-only evidence |

optional solver execution evidence 只属于 local/manual opt-in。默认 CI 不执行 solver。
TestPyPI 和 PyPI publication 都是 manual 且 separately approved；任何默认 CI
路径都不应发布。

TestPyPI and PyPI publication are manual and separately approved.

## 当前建议

CI 声明应限定在实际 workflow 覆盖范围内。clean install、package contents、完整
quality gates 和可选 frontend checks 继续作为 local verification，直到明确批准扩展
CI。

## Coverage status manifest

`validation/ci_coverage_status.json` 记录当前 automatic CI lane、local evidence 和
deferred areas。运行 `python scripts/check_ci_coverage_status.py` 可确认
ubuntu-latest / Python 3.11 仍是 automatic CI baseline，Windows 仍 deferred，
optional solver CI 仍 disabled，upload/tag/release actions 不属于 default behavior。

CI coverage decision matrix 是 `docs/ci_coverage_decision_matrix.zh-CN.md`。
