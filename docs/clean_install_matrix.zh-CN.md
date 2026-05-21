# Clean Install Matrix

当前范围：`main` 上的 `0.9.0rc9.dev0`。PyPI 仍未发布，`0.9.0rc9.dev0`
的 TestPyPI upload 未获批准，也没有 tag/release 授权。

| Install path | Command | Expected result | Requires solver? | Requires frontend? | Requires network? | Publication implication | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Source checkout editable install | `python -m pip install -e ".[test]"` | Package imports、tests 可运行、`optical-spec --help` 可用 | no | no | 可能需要 package index 获取依赖 | none | Development smoke only；不上传。 |
| Wheel install | `python -m pip install dist/optical_spec_agent-0.9.0rc9.dev0-py3-none-any.whl` | Package imports as `0.9.0rc9.dev0`，CLI help 可用，`adapter-list --json` 可用 | no | no | 可能需要 package index 获取依赖 | none | 本地构建；不发布。 |
| sdist install | `python -m pip install dist/optical_spec_agent-0.9.0rc9.dev0.tar.gz` | Package imports as `0.9.0rc9.dev0`，CLI help 可用 | no | no | 可能需要 build/runtime dependencies | none | 本地构建；不发布。 |
| API import smoke | `python scripts/audit_runtime_environment.py` | Runtime imports available 且 package version 匹配 | no | no | no | none | 不启动网络服务。 |
| CLI smoke | `optical-spec --help` 和 `optical-spec adapter-list --json` | CLI 可调用且 adapter registry shape 可用 | no | no | no | none | 不执行 solver。 |
| Examples smoke | `optical-spec validate`、`parse`、`workflow-plan` local fixtures | Offline examples pass | no | no | no | none | 默认不需要 external LLM。 |
| Frontend local dev separate | `cd frontend && npm install && npm run dev` | Local frontend development environment | no | yes | 可能需要 package index | none | 与 Python package install 分离。 |
| Optional solver env separate | `OSA_SOLVER_PYTHON=<path> ...` | 只运行已批准的 readiness 或 optional micro-benchmark path | yes, only when approved | no | environment-specific | none | 从不是 default install 或 smoke 的一部分。 |

## Matrix audit

未来 PyPI 或 v1.0 decision 前运行本地 wheel/sdist clean install matrix：

```bash
OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh
```

该 audit 构建本地 artifacts，在临时 venv 中安装 wheel 和 sdist，检查 version
import 与 CLI smoke，并输出 `CLEAN INSTALL MATRIX PASSED`。

Clean Python install should not run solvers。Wheel/sdist smoke should not run
solvers。Frontend is separate。PyPI publication remains deferred，latest
TestPyPI upload not approved。
