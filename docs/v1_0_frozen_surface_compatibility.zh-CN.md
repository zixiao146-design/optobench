# v1.0 冻结表面兼容性

本文定义 v1.0 狭义冻结公共表面的机器检查 guard。它不会把 rc9 preview API 或 maintainer-governance endpoint 自动提升为冻结合同。

## 冻结表面

- optical-spec console script
- 已文档化的 CLI commands
- core schema public fields
- adapter registry names
- adapter-list --json response shape
- workflow-plan --json top-level response shape
- package version semantics
- no-default solver execution
- no-default external LLM
- no-default proprietary solver requirement

## 未冻结表面

- preview API endpoints
- maintainer-governance endpoints
- generated adapter internals
- raw solver artifacts
- frontend layout
- optional solver execution output details

## Contract Keywords

- documented CLI commands
- adapter-list --json response shape
- workflow-plan --json top-level response shape
- package version semantics

## 兼容性规则

- frozen surface changes require maintainer approval。
- preview APIs do not auto-promote。
- PyPI publication does not freeze preview APIs。
- v1.0.0 release must pass compatibility guards。

## Guard

运行：

```bash
python scripts/check_v1_0_frozen_surface_compatibility.py
```

该 guard 检查 `examples/public_contract/` 下的 public-contract fixtures、当前 public contract manifest，以及本地 CLI/schema/adapter/workflow shape。它不会执行 solver，不会调用 external LLM，不会上传，也不会创建 tag 或 release。

## Promotion Review

rc9 promotion review 记录在 `docs/api_contract_promotion_review.md` 和
`docs/candidate_api_decision_matrix.md`。审阅结果是 no new frozen
promotions。Preview APIs 和 maintainer-governance endpoints 保持 non-frozen，
除非未来 promotion decision 明确更新 manifest、fixtures、docs 和
compatibility guard。
