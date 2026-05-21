# License 与 attribution 审计

## 项目 license 状态

项目在 `pyproject.toml` 中记录 MIT license metadata，并包含仓库 `LICENSE`
文件。本审计是 local-only，不联网查询外部 license 数据库。

## 第三方依赖边界

运行时依赖是 `pyproject.toml` 中声明的 Python package dependencies。前端依赖位于
`frontend/`，不是 Python package dependencies。

Gmsh、Meep、MPB、Optiland 和 Elmer 等开源 solver 名称只用于 optional/manual
validation workflows 的引用。它们不被 bundled 到 Python package 中，也不是默认依赖。
COMSOL、Zemax、Lumerical 以及其他 proprietary solver workflows 也不是默认依赖。

## 材料与资产

材料数据是 preview/design-assist information，必须由用户自行验证。它不是生产级材料
数据库，也不建立 optical correctness。除非仓库中已经包含并经过正常 license /
attribution review 的资产，否则本文不声明 bundled font 或第三方资产。

## 发布边界

PyPI 仍未发布，PyPI publication approval 未授予。本 license 和 attribution 审计不授权
PyPI upload、TestPyPI upload、tag creation 或 GitHub release creation；也不声称
production-grade validation、formal convergence proof 或 optical correctness。
