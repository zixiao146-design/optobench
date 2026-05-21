# CI Coverage Decision Matrix

## 当前状态

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- Automatic CI coverage: ubuntu-latest / Python 3.11
- Local maintainer evidence: macOS
- Windows: not currently covered / deferred
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0: not released

## 决策矩阵

| Coverage decision | Current recommendation | Required approval | Expected value | Maintenance cost | Risk | Blockers | Next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Keep current Linux/Python 3.11 CI | yes | 当前 maintainer 方向即可 | 保持当前 automatic regression baseline | low | platform 覆盖较窄 | none | 保持默认 automatic CI lane |
| Add Python version matrix | candidate for future decision | explicit maintainer CI expansion approval | 增加 allowed Python versions 的证据 | medium | CI runtime 更长，dependency variance 更多 | 需要决定哪些版本是 supported，哪些只是 metadata allowed | future rc9/v1.0 decision 前再审 |
| Add macOS CI | candidate / optional | explicit maintainer CI expansion approval | 把本地 macOS evidence 变成 repeatable CI evidence | medium | macOS runner runtime/cost | 需要决定 macOS 是否是 release blocker | 暂时保留 local macOS evidence |
| Add Windows CI | deferred until compatibility scope is decided | explicit maintainer platform support approval | 暴露 path、shell、console-script assumptions | medium/high | 可能引出平台特定设计问题 | Windows support scope 尚未保证 | 继续记录为 not currently covered |
| Add clean install matrix to CI | candidate if runtime install evidence becomes release blocker | explicit maintainer CI expansion approval | 自动化 wheel/sdist install confidence | medium | install/network flake 和 runtime 增加 | 需要决定 clean install evidence 是否必须 automatic | 继续作为 pre-PyPI/pre-v1.0 local audit |
| Add frontend build to automatic CI | optional, maybe keep smoke/manual if heavy | frontend-scope maintainer approval | 防止 Agent Studio build drift | medium | Node cache/runtime cost 和 frontend scope creep | 当前任务不新增 frontend UI 或 CI expansion | 未批准前保持 separate |
| Add optional solver CI | no, keep manual opt-in only | separate explicit solver CI approval | 可能捕获 solver env drift | high | solver install fragility、platform variance、accidental execution risk | optional solver execution 仍需单独批准 | 不加入默认 solver CI |
| Add TestPyPI/PyPI workflows | manual only, separately approved | exact version 的 TestPyPI/PyPI approval | 批准后提供受控发布路径 | high impact | accidental publication 或 maturity overclaim | PyPI deferred，rc9 TestPyPI upload 未批准 | 保持 no-upload preflight 和 manual workflow boundaries |

## 边界

本矩阵不扩展实际 GitHub Actions matrix。它只记录当前决策状态，帮助后续维护者区分
automatic Linux/Python 3.11 evidence、本地 macOS evidence、deferred Windows
coverage、manual clean install evidence，以及需单独批准的 publication workflow。

本矩阵不批准 optional solver execution、TestPyPI upload、PyPI publication、tag
creation 或 GitHub release creation。
