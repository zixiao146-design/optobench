# Backend Evidence Invariants

Current public prerelease: v0.9.0rc8.
Current main development version: `0.9.0rc9.dev0`.

Backend evidence invariants make the rc9 development branch harder to weaken by
accident. They guard release state, optional solver evidence, preview
boundaries, fixture drift, and publication status without running solvers or
performing any release action.

## Current rc9 Invariant Set

- Package version remains `0.9.0rc9.dev0`.
- Current public prerelease remains `v0.9.0rc8`.
- `v0.9.0rc9` tag has not been created.
- `v1.0.0` tag has not been created.
- PyPI is not published.
- TestPyPI is uploaded and verified only for `0.9.0rc6.dev0`.
- TestPyPI upload for `0.9.0rc9.dev0` has not been performed.
- v1.0 planning is review-ready, but v1.0.0 is not approved.
- rc9 next track remains backend readiness engineering.

## Optional Solver Evidence Invariants

- Gmsh is recorded as executed, passed, reviewed, and accepted as optional
  manual mesh-generation smoke evidence.
- Optiland is recorded as executed, passed, reviewed, and accepted as optional
  manual ray/path smoke evidence.
- Meep is recorded as executed, passed, reviewed, and accepted as optional
  manual PyMeep/FDTD smoke evidence.
- MPB is recorded as executed, passed, reviewed, and accepted as optional
  manual MPB/band-structure smoke evidence.
- Elmer remains deferred and is not Level 3.
- Default gates do not execute solvers.
- Future solver reruns require separate explicit approval records.

## Preview Boundary Invariants

- No production-grade physical validation is claimed.
- No production-grade solver validation is claimed.
- No production-grade FDTD validation is claimed.
- No production-grade MPB validation is claimed.
- No production band-structure validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- External solvers and external LLMs are not required by default.

## Release and PyPI Invariants

- PyPI publication approval remains not granted.
- TestPyPI upload for `0.9.0rc9.dev0` remains not authorized.
- No tag creation is approved.
- No GitHub release creation is approved.
- No upload command is authorized by these invariants.

## How to Run

```bash
python scripts/check_backend_evidence_invariants.py
```

Optional JSON report:

```bash
OSA_BACKEND_INVARIANTS_REPORT=/tmp/osa-backend-invariants.json \
  python scripts/check_backend_evidence_invariants.py
```

Expected output:

```text
BACKEND EVIDENCE INVARIANTS PASSED
NO SOLVER EXECUTION PERFORMED
NO EXTERNAL LLM CALLED
NO UPLOAD PERFORMED
NO TAG CREATED
NO RELEASE CREATED
```

## API Surface Drift

Backend evidence invariants now pair with
`scripts/check_api_surface_classification.py`, which ensures every `/api/*`
endpoint is classified as frozen, candidate-stable, preview, maintainer
governance, or non-contract. The checker does not execute solvers, upload,
create tags, or create releases.
