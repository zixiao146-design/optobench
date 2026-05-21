# CI 与平台兼容性矩阵

## 当前包状态

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0 tag: not created

## CI Workflow 清单

| Workflow | 触发方式 | 当前用途 | 发布行为 |
| --- | --- | --- | --- |
| ci.yml | push / pull_request | 默认 tests、build、CLI examples | no upload, no tag, no release |
| docs.yml | pull_request / workflow_dispatch | docs、CLI surface、artifact contracts | no upload, no tag, no release |
| test.yml | workflow_dispatch | extended tests 与 deterministic benchmark reports | 只上传 workflow artifact，不发布 package |
| benchmarks.yml | workflow_dispatch | deterministic benchmark reports | 只上传 workflow artifact，不发布 package |
| release-dry-run.yml | workflow_dispatch | release dry run 与 twine check | no upload, no tag, no release |
| testpypi-trusted-publish.yml | workflow_dispatch 加显式输入 | TestPyPI Trusted Publishing 路径 | 仅手动，rc9.dev0 未批准 |
| create-prerelease.yml | workflow_dispatch 加显式输入 | 历史 v0.9.0rc1 prerelease helper | 仅历史手动 helper |

## 平台覆盖

| Platform | CI coverage | Local/manual coverage | 当前声明 |
| --- | --- | --- | --- |
| Linux | yes, `ubuntu-latest` | release smoke 与 quality gates 可本地运行 | 默认 CI 覆盖 |
| macOS | not currently automatic | maintainer local checks run on macOS | local/manual coverage only |
| Windows | not currently automatic | not currently recorded | deferred / not currently covered |

平台兼容性声明不能超过实际覆盖。当前 automatic CI 主要覆盖 Linux；macOS 是
maintainer 本地证据；Windows 目前不声明覆盖。

## Python 版本覆盖

| 来源 | 覆盖 |
| --- | --- |
| `pyproject.toml` source of truth | `requires-python >=3.11` |
| GitHub Actions CI | Python 3.11 |
| Local clean install / runtime audits | 当前 maintainer Python，由脚本记录 |
| Optional solver profiles | 独立 solver Python profile，不属于默认安装 |

Do not overclaim untested Python versions. `requires-python` 只定义安装下限；
CI 和本地 evidence 记录实际跑过的版本。

## 默认 no-solver / no-upload 边界

- CI must not execute optional solvers by default.
- CI must not set any `OSA_RUN_OPTIONAL_*_VALIDATION=1` variable by default.
- CI must not upload TestPyPI or PyPI by default.
- CI must not create tags or GitHub releases by default.
- Trusted Publishing 和 prerelease workflow 仍是手动且单独批准。

## 当前缺口

- Windows coverage is absent and deferred.
- broader Python matrix coverage is absent；当前 automatic CI version 是 Python 3.11。
- TestPyPI upload for 0.9.0rc9.dev0 未批准、未执行。
- PyPI remains unpublished.
- External solver CI 不是默认路径，仍需手动/批准。

运行 `python scripts/audit_ci_workflows.py` 可在本地验证这些 workflow safety
boundaries。

## CI coverage decision package

rc9 CI coverage decision package 记录：没有 explicit approval 时，不扩展实际
GitHub Actions matrix：

- CI coverage decision matrix: `docs/ci_coverage_decision_matrix.zh-CN.md`
- Python version support policy: `docs/python_version_support_policy.zh-CN.md`
- Platform support policy: `docs/platform_support_policy.zh-CN.md`
- CI matrix expansion plan: `docs/ci_matrix_expansion_plan.zh-CN.md`
- CI coverage status manifest: `validation/ci_coverage_status.json`
- CI coverage status checker: `python scripts/check_ci_coverage_status.py`

Current recommendation: automatic CI 继续保持 Linux/Python 3.11，macOS 保持
local maintainer evidence，Windows deferred / not currently covered，不新增
optional solver CI，也不把 TestPyPI/PyPI publishing 行为加入 automatic CI。
