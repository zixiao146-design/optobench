# Preview API Policy

## Purpose

Preview APIs 允许 rc9 的 backend evidence、diagnostics、calculators 和
governance 能力被本地工具与 fixtures 覆盖，同时避免把每个 endpoint 都误认为
frozen v1.0 public contract。

## Policy

- Preview APIs 在 v1.0 之前可能变化，除非被明确 promoted。
- Preview APIs 需要 docs、fixtures 和 tests。
- Fixture coverage 是 regression evidence，不等于 public-contract freeze。
- Evidence / governance endpoints 面向 maintainer。
- Public users 应优先依赖 frozen CLI、schema、adapter registry 和
  workflow-plan surfaces。
- PyPI publication 不意味着 preview API freeze。
- Preview APIs 不意味着生产级物理验证、生产级 solver 验证、形式化收敛证明或光学正确性。

## Promotion

从 preview promoted 到 candidate-stable 或 frozen 需要明确 maintainer decision、
manifest update、tests、必要时 migration notes，以及 release governance review。
Promotion requests 使用 `docs/api_contract_promotion_workflow.md` 和
`docs/api_change_requests/api_surface_classification_change_template.md`。
API fixture stability alone is not sufficient.

## Safety

Preview endpoints 必须保持不默认执行 external solver、不默认调用 external LLM、
不上传、不创建 tag、不创建 release 的边界；该流程不会运行 solver。

## Frozen Surface Compatibility

`docs/v1_0_frozen_surface_compatibility.md` 和
`scripts/check_v1_0_frozen_surface_compatibility.py` 用于守护 frozen
CLI/schema/adapter/workflow surface。Preview APIs 在显式 promotion 之前保持
non-frozen；PyPI publication 不意味着 preview API freeze。

## rc9 Promotion Review

rc9 promotion review 保持 preview APIs 为 preview。审阅记录见
`docs/api_contract_promotion_review.md`，endpoint decisions 见
`docs/candidate_api_decision_matrix.md`。未来 promotion 需要 promotion
workflow 和 maintainer decision；不会由 PyPI publication 或 fixture stability
自动触发。
