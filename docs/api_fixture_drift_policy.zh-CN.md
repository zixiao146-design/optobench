# API Fixture 漂移策略

当前公开候选版本：v0.9.0rc8。
当前 main 开发版本：`0.9.0rc9.dev0`。

API fixtures 是后端回归证据。它们记录本地 Agent API response shape 和 safety
flags，使 frontend 与文档工作可以在不依赖 live deployment 的情况下发现 contract
drift。

## 何时更新 Fixture

只有在 API response shape 有意变化、新 endpoint 被添加，或文档化字段被有意重命名时
才更新 fixture。Fixture 更新应像 contract change 一样审查，因为它可能掩盖 release
状态、PyPI 状态、solver 状态或 validation boundary 的漂移。

## 如何更新 Fixture

1. 完成 backend/API 改动。
2. 重新生成或编辑受影响的 fixture response。
3. 更新 `examples/api/frontend_fixture_manifest.json`。
4. 运行：

```bash
python scripts/check_api_fixtures.py
```

5. 运行后端证据不变量检查：

```bash
python scripts/check_backend_evidence_invariants.py
```

## 漂移规则

- Fixture 更新不得隐藏 PyPI publication 被批准或已发布。
- Fixture 更新不得隐藏 TestPyPI upload 授权。
- Fixture 更新不得隐藏 tag 或 GitHub release 授权。
- Fixture 更新不得隐藏 solver execution state 变化。
- Fixture 更新不得声明 production-grade validation。
- Fixture 更新不声明 formal convergence proof。
- Fixture 更新不得声明 optical correctness。
- Fixture manifest 必须与每个 response file 保持同步。
- 仅更新或检查 fixtures 不需要新增 frontend UI。

## 安全边界

`python scripts/check_api_fixtures.py` 使用本地 TestClient 调用。它不需要网络访问，
不执行外部 solver，不调用外部 LLM，不上传 package，不创建 tag，也不创建 release。
