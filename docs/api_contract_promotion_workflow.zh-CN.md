# API Contract Promotion Workflow

Promotion 是把某个 API surface 移动到更强 contract bucket 的显式流程。
Promotion 永远不会自动发生。

## Promotion levels

1. Preview -> candidate-stable。
2. Candidate-stable -> frozen。
3. Frozen -> breaking-change policy。

## Promotion 到 candidate-stable

preview endpoint 进入 candidate-stable 前需要：

- 稳定 request/response fixture history。
- 完整 docs。
- 稳定 safety flags。
- 没有已知 contract drift。
- Maintainer approval。
- 更新 `docs/public_contract_manifest.json`。
- `python scripts/check_api_surface_classification.py` 通过。

## Promotion 到 frozen

candidate-stable endpoint 进入 frozen v1.0 public contract 前需要：

- Explicit maintainer approval。
- v1.0 public contract impact review。
- Migration risk review。
- Backwards compatibility review。
- `api_contract_version` decision。
- Release notes update。
- 更新 docs、fixtures、manifest 和 tests。

## Breaking changes

一旦 surface 进入 frozen，删除、rename、不兼容 request/response 变更或语义变更
必须遵循 `docs/v1_0_breaking_change_policy.md`。

## 边界

- API fixture stability alone is not sufficient for promotion。
- PyPI publication does not imply promotion。
- Promotion 不隐含生产级验证、形式化收敛证明或光学正确性。
