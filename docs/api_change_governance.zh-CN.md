# API 变更治理

## 目的

API 变更治理用于防止 rc9 开发期间出现 public contract drift。它确保
preview endpoint 不会被误认为已经进入 frozen v1.0 public contract，并让
v1.0 对外契约保持窄、明确、可审阅。

本策略适用于未来任何 `/api/*` 新增、删除、模型变更、分类变更、promotion、
deprecation 或 rename。

## 变更类型

- 新增 endpoint。
- 删除 endpoint。
- 修改 request model。
- 修改 response model。
- 修改 classification bucket。
- 将 preview promotion 到 candidate-stable。
- 将 candidate-stable promotion 到 frozen。
- deprecate endpoint。
- rename endpoint。

## 新增任何 `/api/*` endpoint 前的必需审阅

每个新 endpoint 合并前都必须有简短审阅记录：

- endpoint path。
- HTTP method。
- purpose。
- classification bucket。
- API fixture decision。
- docs link。
- safety flags。
- release/PyPI implication。
- 是否影响 v1.0 frozen contract。
- 如果 promotion 到 candidate-stable 或 frozen，必须有 maintainer approval。

冻结之后新增 endpoint 的默认分类是 preview 或 maintainer-governance，除非有单独
maintainer decision 明确说明。

## 必需测试

- OpenAPI test。
- Fixture test，或者明确 no-fixture reason。
- `python scripts/check_api_surface_classification.py`。
- Docs index coverage。
- 如果 endpoint 带有 release、publication、solver、evidence 或其他状态语义，
  需要 release engineering checks。

## 非目标

- 不自动 promotion 到 frozen。
- 不隐含 PyPI 发布。
- 不隐含生产级验证。
- 不隐含形式化收敛证明。
- 不隐含光学正确性。
- 不引入默认 external solver、external LLM、upload、tag 或 release 行为。

## rc9 Promotion Review

当前 promotion review 记录在 `docs/api_contract_promotion_review.md`；
endpoint-by-endpoint decision matrix 为
`docs/candidate_api_decision_matrix.md`；promotion readiness 使用
`docs/api_promotion_readiness_checklist.md`；未来 promotion decisions 应使用
`docs/api_change_requests/api_contract_promotion_decision_template.md`。
本次 rc9 review 记录 no new frozen promotions。
