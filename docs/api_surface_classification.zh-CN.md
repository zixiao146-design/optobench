# API Surface Classification

本文对 rc9 阶段的 CLI、API、schema、example 和 evidence surface 做分级，
避免早前获批的 v1.0 public-contract freeze 被后续后端 API 自动扩大。

## Frozen / v1.0 Public Contract

冻结范围保持窄而明确：

- `optical-spec` console script。
- 已文档化并由 contract tests 覆盖的 CLI commands。
- core schema public fields。
- adapter registry names：`meep`、`mpb`、`gmsh`、`elmer`、`optiland`。
- `adapter-list --json` top-level shape。
- `workflow-plan --json` top-level shape。
- 不默认执行 solver、不默认调用 external LLM、不默认依赖 proprietary solver 的保证。

freeze 之后新增的 `/api/*` endpoint 不会自动成为 v1.0 frozen public
contract。

## Candidate-stable

Candidate-stable surface 有文档、fixture 和测试覆盖，但仍属于
`api_contract_version: "0.1"`，除非 maintainer 明确批准 promotion，否则不是完整
v1.0 frozen API。

- Local Agent API base contract version `0.1`。
- core local API endpoints，例如 `/api/health`、`/api/version`、
  `/api/adapters`、`/api/schema`、`/api/parse`、`/api/validate`、
  `/api/workflow-plan`、`/api/adapter-preview`、`/api/examples`、
  `/api/agent-trace`、`/api/agent-session`。
- Backend evidence summary 可作为 maintainer-facing stable-enough evidence，
  但仍是 governance evidence，不是 user-facing v1.0 frozen API。

## Preview / rc9 Evolving

Preview endpoints 需要文档、fixtures 和 tests，但在 v1.0 之前仍可能变化，除非被明确
promoted：

- application-domain benchmark endpoints。
- optical calculator endpoints。
- source、monitor、observable diagnostics endpoints。
- adapter-native mapping 和 golden-coverage endpoints。
- material diagnostics endpoints。
- optional solver readiness / evidence endpoints。
- backend validation maturity endpoint。

Preview API 的稳定性来自 fixture-backed regression evidence，不等同于 v1.0
public-contract freeze。

## Maintainer-evidence / Governance Surface

这些 surface 主要服务 release governance 和 maintainer review：

- backend capability report。
- backend evidence summary。
- backend evidence invariants。
- optional solver evidence records。
- validation maturity matrix。
- API surface classification checks。

Governance surface 可以随着 readiness 流程演进而调整。

## Explicitly Not Public Contract

以下内容不是 public contract：

- generated adapter internals。
- raw solver artifacts。
- optional solver execution outputs。
- frontend layout。
- internal agent trace implementation details。
- proprietary 或 future integrations。

## Guard

运行：

```bash
python scripts/check_api_surface_classification.py
```

该 checker 会读取 `docs/public_contract_manifest.json`，从本地 FastAPI app
收集 `/api/*` endpoint，并在任何 endpoint 未分类时失败。
它也会验证 governance metadata，并输出
`API CHANGE GOVERNANCE CHECKS PASSED` 和
`API CONTRACT PROMOTION REVIEW PASSED`。

不会执行 solver、不会上传、不会创建 tag、不会创建 release。

## 变更治理

API classification changes 遵循 `docs/api_change_governance.md`。新增
endpoint 必须使用 `docs/api_endpoint_addition_checklist.md`，promotion 必须遵循
`docs/api_contract_promotion_workflow.md`，deprecation 必须遵循
`docs/api_deprecation_policy.md`，classification changes 应使用
`docs/api_change_requests/api_surface_classification_change_template.md`。
Promotion 永远不会自动发生。

## rc9 Promotion Review

rc9 promotion review 记录在 `docs/api_contract_promotion_review.md` 和
`docs/candidate_api_decision_matrix.md`。

- Promotion review completed: yes.
- Promotion review result: no new frozen promotions.
- Candidate-stable APIs remain candidate-stable.
- Preview APIs remain preview.
- Maintainer-governance endpoints remain maintainer-facing.
- Future promotion requires an explicit decision record and maintainer approval.
