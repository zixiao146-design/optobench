# PyPI 元数据 readiness 审计

## 当前状态

- Package name：`optical-spec-agent`
- Version：`0.9.0rc9.dev0`
- 当前公开候选版本：v0.9.0rc8
- PyPI：未发布
- TestPyPI：仅上传并验证 0.9.0rc6.dev0
- 0.9.0rc9.dev0 的 TestPyPI 上传：未执行
- PyPI 发布批准：未授予
- 上传命令授权：否

## 元数据范围

- README / long description readiness：`README.md` 存在，并作为项目 long
  description 来源。
- License：MIT metadata 存在，`LICENSE` 文件存在。
- Classifiers：本次审计不强制要求，但未来发布前应复核。
- Console script：`pyproject.toml` 声明了 `optical-spec`。
- Dependency boundary：默认依赖不包含外部 solver、proprietary solver、外部 LLM
  provider 或前端 packages。
- Package contents：wheel/sdist 应包含 Python package 和 CLI/API modules，不应包含
  generated frontend 或 cache artifacts。
- Runtime compatibility：`docs/runtime_compatibility_matrix.md` 根据
  `pyproject.toml` 记录 Python version expectations，并限制 support claims。
- Clean install：`docs/clean_install_matrix.md` 记录 source、wheel 和 sdist
  install smoke expectations，且不执行 solver 或 frontend。

## 元数据风险

- PyPI 上同一版本文件基本是永久性的。
- 错误 metadata 可能需要新版本修正。
- PyPI 发布可能让用户误以为项目成熟度高于文档声明。
- PyPI 发布不代表 production-grade validation、solver availability、formal
  convergence proof 或 optical correctness。

## 当前建议

保持 PyPI deferred。没有 upload command 被授权。发布讨论前运行
`python scripts/audit_packaging_metadata.py` 和
`python scripts/audit_runtime_environment.py`；本地 build 后运行
`python scripts/audit_package_contents.py` 和
`OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh`。
