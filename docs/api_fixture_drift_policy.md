# API Fixture Drift Policy

Current public prerelease: v0.9.0rc8.
Current main development version: `0.9.0rc9.dev0`.

API fixtures are backend regression evidence. They capture local Agent API
response shapes and safety flags so frontend and documentation work can detect
contract drift without requiring a live deployment.

## When to Update Fixtures

Update fixtures only when the API response shape intentionally changes, a new
endpoint is added, or a documented field is deliberately renamed. Fixture
updates should be reviewed like contract changes because they can hide drift in
release state, PyPI state, solver state, or validation boundaries.

## How to Update Fixtures

1. Make the backend/API change.
2. Regenerate or edit the affected fixture response.
3. Update `examples/api/frontend_fixture_manifest.json`.
4. Run:

```bash
python scripts/check_api_fixtures.py
```

5. Run backend evidence invariants:

```bash
python scripts/check_backend_evidence_invariants.py
```

6. Run API surface classification:

```bash
python scripts/check_api_surface_classification.py
```

## Drift Rules

- Fixture updates must not hide PyPI publication becoming approved or published.
- Fixture updates must not hide TestPyPI upload authorization.
- Fixture updates must not hide tag or GitHub release authorization.
- Fixture updates must not hide solver execution state changes.
- Fixture updates must not claim production-grade validation.
- Fixture updates must not claim formal convergence proof.
- Fixture updates must not claim optical correctness.
- The fixture manifest must stay current with each response file.
- No frontend UI change is required just to update or check fixtures.
- Fixture updates must not hide a change from candidate-stable to preview or
  from preview to frozen.

## Safety Boundary

`python scripts/check_api_fixtures.py` uses local TestClient calls. It does not require network access, execute external solvers, call external LLMs, upload packages, create tags, or create releases.

`python scripts/check_api_surface_classification.py` is also local-only and
guards that every `/api/*` endpoint remains classified in
`docs/public_contract_manifest.json`.
