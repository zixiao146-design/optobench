# API Contract Promotion Review

## 当前状态

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- v1.0 public contract freeze: approved
- Frozen surface compatibility guard: available
- API surface classification: available
- PyPI: not published
- v1.0.0: not released

## 审阅原则

- No automatic promotion.
- Fixture stability alone is not enough.
- PyPI publication does not imply promotion.
- Preview/governance endpoints remain non-frozen unless explicitly approved.
- Candidate-stable endpoints require stability, docs, fixture, compatibility, and maintainer review before promotion.

## 已审阅分类

- Frozen: CLI、schema、adapter registry、workflow JSON shape 和 no-default execution guarantees。
- Candidate-stable: 带有 `api_contract_version` 0.1 的 Local Agent API core endpoints。
- Preview: rc9 仍在演进的 diagnostics、calculator、material、application-domain 和 validation endpoints。
- Maintainer-governance: backend capability/evidence 与 release-governance endpoints。
- Non-contract: generated internals、raw solver artifacts、frontend layout 和 future/proprietary integrations。

## 当前决定

- Keep existing frozen surface unchanged.
- Keep candidate-stable APIs candidate-stable.
- Keep preview APIs preview.
- Keep governance/evidence APIs maintainer-facing.
- No endpoint promoted to frozen in this review.

## 未来可重新评估的候选项

以下仅为 future consideration only，not promoted now，并且 requires maintainer approval：

- Local Agent API core health/version/schema endpoints 可在最终 v1.0 API impact review 后考虑 candidate-to-frozen review。
- `/api/adapters`、`/api/parse`、`/api/validate` 和 `/api/workflow-plan` 与 frozen CLI/schema/workflow surface 对应，但现在仍保持 candidate-stable。
- `/api/backend-evidence-summary` 可作为 maintainer workflow 的 stable-enough evidence，但它仍属于 governance evidence，not promoted now。
- Application-domain benchmark summary endpoints 可在更长 fixture history 后考虑，但现在仍保持 preview。

## 明确不晋升

本次审阅明确不将以下内容晋升为 frozen：

- Backend evidence/governance endpoints.
- Optional solver readiness/evidence endpoints.
- Application domain benchmark endpoints.
- Raw adapter preview internals.
- Generated solver artifact details.
- Frontend layout.

## 安全边界

- No tag creation is authorized.
- No GitHub release is authorized.
- No TestPyPI upload is authorized.
- No PyPI publication is authorized.
- No production-grade validation claim is authorized.
- No formal convergence proof claim is authorized.
- No optical correctness claim is authorized.
