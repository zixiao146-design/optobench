# CI Matrix Expansion Plan

本计划记录未来可能的扩展。它不修改 GitHub Actions，不新增 macOS/Windows jobs，
不发布 package，也不批准 release。

| Phase | Required changes | Risks | Expected runtime cost | Rollback plan | Approval needed |
| --- | --- | --- | --- | --- | --- |
| 1. Keep current CI and strengthen docs/guards | 保持 ubuntu-latest / Python 3.11 automatic CI；维护 local audits 和 status manifest | 覆盖仍较窄 | 当前 CI 之外无新增 | 如 drift，修正或移除 docs/checker change | 当前 maintainer direction |
| 2. Add Python version matrix on Linux | 决定目标版本后扩展 `actions/setup-python` matrix | Dependency variance 和 CI runtime 增长 | medium | 回退到 Python 3.11 only | explicit CI expansion approval |
| 3. Add macOS CI for Python package smoke | 新增 macOS tests/build 或较小 smoke lane | runner availability 和 runtime cost | medium | 禁用 macOS lane，保留 local evidence | explicit platform expansion approval |
| 4. Add clean install matrix in CI | build 后新增 wheel/sdist install smoke | install/network flake 增加 | medium/high | clean install 保持 local pre-release audit | explicit release-gate approval |
| 5. Consider Windows after path/file/CLI assumptions are reviewed | review path handling、shell behavior、console scripts 后再加 Windows job | 可能引出平台特定 code/docs change | medium/high | 标记 Windows deferred 并移除 job | explicit Windows support approval |
| 6. Keep optional solver execution manual-only | 不扩展 workflow；保持 default no-execute | manual evidence 可能 drift | none | 继续要求 explicit solver approvals | 任何未来改变都需 separate solver execution approval |

## Current recommendation

暂不扩展 CI matrix。Automatic coverage 继续保持 Linux/Python 3.11，macOS 作为
local maintainer evidence，Windows deferred，optional solver execution 保持
manual-only，直到具体 maintainer decision 改变这些边界。
