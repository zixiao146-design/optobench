# 依赖边界策略

## 当前状态

- 当前公开候选版本：v0.9.0rc8
- 当前 main 开发版本：0.9.0rc9.dev0
- PyPI：未发布
- TestPyPI：仅上传并验证 0.9.0rc6.dev0
- PyPI 发布批准：未授予
- 上传命令授权：否

## 默认依赖边界

默认 Python 包安装不得要求外部 solver、外部 LLM、proprietary solver 软件或前端构建依赖。

- 外部 solver 不是默认依赖。
- 外部 LLM provider 不是默认依赖。
- proprietary solver 不是默认依赖。
- 前端依赖位于 `frontend/`，不是 Python package dependencies。
- `optical-spec` console script 必须在没有 solver packages 的情况下可用。

## 可选 solver 边界

Gmsh、Meep、MPB、Optiland 和 Elmer 仍是 optional/manual validation paths。
Gmsh、Optiland、Meep 和 MPB 的已记录证据只是历史 smoke evidence。Elmer 仍然
deferred，且不是 Level 3。

PyPI 发布不代表 solver 可用。用户从 package index 安装 Python 包时，不应默认安装
Meep、MPB、Gmsh、Optiland、Elmer、COMSOL、Zemax、Lumerical 或前端 packages。

## 审计

- Packaging metadata audit：`python scripts/audit_packaging_metadata.py`
- 本地 build 之后的 package contents audit：
  `python -m build && python scripts/audit_package_contents.py`
- Runtime environment audit：`python scripts/audit_runtime_environment.py`
- 本地 build 之后的 clean install matrix audit：
  `OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`

这两个审计都是 local-only；不会 upload、publish、创建 tag/release、运行 solver 或调用外部 LLM。

Runtime compatibility matrix 位于 `docs/runtime_compatibility_matrix.md`。
Clean install matrix 位于 `docs/clean_install_matrix.md`。Clean wheel/sdist
install smoke 不应安装 frontend dependencies，也不应运行 solvers。
