# API Promotion Readiness Checklist

Use this checklist before any surface moves from preview to candidate-stable or
from candidate-stable to frozen. Passing this checklist does not itself approve
promotion.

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

## Promotion Boundary

- Promotion is never automatic.
- API fixture stability alone is not enough.
- PyPI publication does not imply promotion.
- Production-grade validation, formal convergence proof, and optical correctness
  are not implied by API promotion.
- Frozen promotion requires an explicit maintainer decision and an updated
  compatibility baseline.
