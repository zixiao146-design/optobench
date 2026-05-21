# API Promotion Readiness Checklist

在任何 surface 从 preview 晋升到 candidate-stable，或从 candidate-stable
晋升到 frozen 之前，使用此 checklist。通过 checklist 本身不等于批准 promotion。

- Stable request model.
- Stable response model.
- Fixture history.
- Docs complete.
- Backward compatibility assessment.
- Safety flags stable.
- No known drift.
- User-facing need.
- Maintainer approval.
- Release notes impact.
- API contract version impact.
- PyPI implication reviewed.
- Migration plan if needed.

## Promotion 边界

- Promotion is never automatic.
- API fixture stability alone is not enough.
- PyPI publication does not imply promotion.
- API promotion 不暗示 production-grade validation、formal convergence proof 或 optical correctness。
- Frozen promotion requires an explicit maintainer decision and an updated
  compatibility baseline。
