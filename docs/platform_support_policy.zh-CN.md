# Platform Support Policy

## 当前平台证据

- Linux CI coverage currently exists through ubuntu-latest / Python 3.11.
- macOS local maintainer evidence exists through local verification runs.
- Windows coverage is not currently guaranteed and remains deferred.

Platform support claim 不应超过已有 tested evidence。文档和 release notes 应区分
automatic CI coverage、local maintainer evidence，以及 deferred / not currently
covered platforms。

## Scope boundaries

- Frontend platform behavior 与 Python package runtime support 分开。
- Optional solver platform support 是 environment-specific，不属于 default Python install。
- Gmsh、Optiland、Meep 和 MPB evidence 仍只是 optional manual smoke evidence。
- Elmer remains deferred and not Level 3。
- 即使未来 PyPI publication 获批，也不意味着 Windows support、solver availability
  或 production-grade validation。

未来 Windows/macOS CI expansion 需要 explicit maintainer decision，并且应在支持声明
变化前记录。
