# 后端证据不变量

当前公开候选版本：v0.9.0rc8。
当前 main 开发版本：`0.9.0rc9.dev0`。

后端证据不变量用于防止 rc9 开发分支在未来改动中意外削弱证据边界。它检查
release 状态、可选 solver 证据、preview 边界、fixture 漂移以及发布状态，
但不运行 solver，也不执行任何 release 动作。

## 当前 rc9 不变量集合

- package version 保持 `0.9.0rc9.dev0`。
- 当前公开 prerelease 保持 `v0.9.0rc8`。
- `v0.9.0rc9` tag 尚未创建。
- `v1.0.0` tag 尚未创建。
- PyPI 尚未发布。
- TestPyPI 仅上传并验证过 `0.9.0rc6.dev0`。
- `0.9.0rc9.dev0` 的 TestPyPI upload 尚未执行。
- v1.0 planning 已处于 review-ready，但 v1.0.0 尚未批准。
- rc9 next track 仍然是 backend readiness engineering。

## 可选 Solver 证据不变量

- Gmsh 记录为 executed、passed、reviewed、accepted，仅作为 optional manual
  mesh-generation smoke evidence。
- Optiland 记录为 executed、passed、reviewed、accepted，仅作为 optional manual
  ray/path smoke evidence。
- Meep 记录为 executed、passed、reviewed、accepted，仅作为 optional manual
  PyMeep/FDTD smoke evidence。
- MPB 记录为 executed、passed、reviewed、accepted，仅作为 optional manual
  MPB/band-structure smoke evidence。
- Elmer 保持 deferred，并且不是 Level 3。
- 默认 gate 不执行 solver。
- 未来 solver rerun 需要单独的显式 approval record。

## Preview 边界不变量

- 不声明 production-grade physical validation。
- 不声明 production-grade solver validation。
- 不声明 production-grade FDTD validation。
- 不声明 production-grade MPB validation。
- 不声明 production band-structure validation。
- 不声明 formal convergence proof。
- 不声明 optical correctness。
- 默认不需要外部 solver 或外部 LLM。

## Release 和 PyPI 不变量

- PyPI publication approval 仍未 granted。
- `0.9.0rc9.dev0` 的 TestPyPI upload 仍未授权。
- 未授权创建 tag。
- 未授权创建 GitHub release。
- 这些不变量不授权任何 upload command。

## 运行方式

```bash
python scripts/check_backend_evidence_invariants.py
```

可选 JSON 报告：

```bash
OSA_BACKEND_INVARIANTS_REPORT=/tmp/osa-backend-invariants.json \
  python scripts/check_backend_evidence_invariants.py
```

期望输出：

```text
BACKEND EVIDENCE INVARIANTS PASSED
NO SOLVER EXECUTION PERFORMED
NO EXTERNAL LLM CALLED
NO UPLOAD PERFORMED
NO TAG CREATED
NO RELEASE CREATED
```

