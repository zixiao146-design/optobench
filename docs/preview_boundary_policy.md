# Preview Boundary Policy

This policy defines the boundary for optical-spec-agent backend evidence in
`0.9.0rc8`. The backend is useful as a deterministic optical design
assistant, but its current evidence must remain preview/design-assist.

## What Preview/Design-Assist Means

Users can rely on the backend to:

- route supported optical design goals to deterministic templates and domains;
- report missing critical and optional inputs;
- run local analytic calculators for sanity-checked previews;
- generate adapter-native source/monitor metadata previews;
- keep external solver, external LLM, upload, tag, and release actions disabled by default;
- expose evidence through local scripts and API responses.

Users must verify:

- material constants and wavelength-dependent data;
- solver-specific source, monitor, mesh, and boundary settings;
- physical accuracy, convergence, and tolerances;
- production workflow suitability.

## Component Boundaries

| Component | Boundary |
| --- | --- |
| Materials | Local curated preview catalog; not a production-grade optical constants database. |
| User material library | User-supplied JSON/CSV/text records are preview/design-assist only, remain `user_must_verify=true`, and do not silently override builtin materials. |
| Requirement intake | Deterministic draft extraction and recommended questions; fields are proposed/inferred unless independently confirmed. |
| Local RAG grounding | Lexical local retrieval only; not a factual guarantee, convergence proof, or optical correctness claim. |
| Requirement intake benchmarks | Local deterministic quality baselines; safety invariants hard fail, parsing/question gaps remain warnings and are not production validation. |
| Requirement intake warning reduction | rc9+1 Phase 4b reduces warning counts through deterministic parser/RAG improvements only; quality evidence is still not production validation. |
| Local RAG quality report | Local retrieval quality baseline over current source IDs; source/keyword hits are retrieval evidence only, not a correctness proof. |
| Requirement review and draft export | Review-only merge of user answers into draft `OpticalSpec` JSON; incomplete drafts keep warnings and are not solver-ready or production-ready. |
| Requirement review handoff matrix | Local preview compatibility evidence for validate, adapter-preview, and workflow-plan paths; `not_applicable` paths are intentionally skipped and blocked/warn states are preserved. |
| Requirement handoff helper | Draft-to-preview request shaping only; structures existing draft values, preserves missing fields, and never runs solvers or fabricates complete specs. |
| Requirement handoff readiness UI | Agent Studio display of backend `handoff_readiness`; source-of-truth preview guidance only, with manual guarded preview buttons and no automatic solver/LLM/upload/tag/release action. |
| External LLM provider scaffold | Disabled by default; opt-in provider metadata and mocked tests only unless future gates are explicitly enabled. |
| Requirement Intake frontend workspace | Agent Studio preview UI for intake, user materials, local RAG, and provider metadata; defaults to `use_external_llm=false`, displays `user_must_verify=true`, and has no solver/upload/tag/release controls. |
| LLM prompt audit hardening | Redacted prompt preview, audit metadata, and local mock suggestions only; not real external LLM access, not confirmation, and not a correctness proof. |
| Calculators | Sanity-checked analytic previews; not production-grade physical validation. |
| Application domains | Benchmarks check deterministic routing and diagnostics, not physical correctness. |
| Source/monitor models | Preview metadata only; no real solver monitor result is claimed. |
| Adapter mappings | Adapter-native semantic previews; real results require explicit solver execution. |
| Optional solver micro-benchmarks | Manual, explicit opt-in only; default tests, smoke, quality gates, and release gates do not run solvers. |
| Optional solver readiness | Profile-aware availability detection, approval matrix, and execution approval packet only; no solver execution, PyPI/TestPyPI upload, tag, or release authorization. |
| Local solver runtime detection | Gmsh, Meep, MPB, and Elmer runtime/version detection only; unavailable runtimes are diagnostics, not failures. |
| Gmsh smoke gate | Dry-run/mock by default; live Gmsh requires explicit env gates and a CLI acknowledgement, is not exposed through the API, and is local mesh path smoke only. |
| Sub-agents | Deterministic backend roles; not independent autonomous services. |
| Frontend | UI/demo surface; not validation evidence. |

## Publication Boundary

PyPI publication, if later approved, would not imply production-grade physical
validation. Release or packaging status is separate from physical validation,
solver convergence, and material-data verification.

## Not Claimed

- No production-grade physical validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- No guaranteed accuracy is claimed.
- No external solver execution is performed by default.
- Optional solver-backed validation is manual and explicit opt-in only.
- Optional solver readiness checks do not execute solver binaries and do not
  authorize publication or release actions.
- Optional solver execution approval packets and pending records prepare future
  review only; they do not authorize solver execution by themselves.
- Phase 7A Gmsh smoke dry-run/mock paths do not run Gmsh. A future live run
  requires `OSA_ENABLE_LOCAL_SOLVER_EXECUTION=1`, `OSA_ENABLE_GMSH_SMOKE=1`,
  `--live`, and `--i-understand-this-runs-local-solver`; it remains local smoke
  evidence only.
- The approved Gmsh-only 2026-05-20 micro-benchmark is recorded as optional
  manual mesh generation smoke evidence, not optical correctness evidence; the
  review decision does not approve Optiland, Meep, MPB, Elmer, or any future
  Gmsh rerun.
- The separately approved Optiland-only 2026-05-20 micro-benchmark is reviewed
  and accepted as optional manual ray/path smoke evidence, not lens design
  validation; it does not approve Meep, MPB, Elmer, or any future Optiland
  rerun.
- The separately approved Meep-only 2026-05-20 micro-benchmark used
  `OSA_SOLVER_PYTHON` and is reviewed and accepted only as optional manual
  PyMeep/FDTD smoke evidence; it does not approve MPB, Elmer, or any future
  Meep rerun.
- The separately approved MPB-only 2026-05-20 micro-benchmark used
  `OSA_SOLVER_PYTHON` and `meep.mpb` and is reviewed/accepted only as optional
  manual MPB/band-structure smoke evidence; it does not approve Elmer or any
  future MPB rerun.
- `optional_solver_evidence_summary.md`, `rc8_backend_readiness_review.md`, and
  `solver_evidence_validation_maturity_mapping.md` consolidate those reviewed
  optional solver records for rc8 backend readiness review only; they do not
  authorize PyPI/TestPyPI upload, tag/release creation, `v1.0.0`, additional
  solver execution, production-grade solver validation, formal convergence
  proof, or optical correctness claims.
- `OSA_SOLVER_PYTHON` can calibrate import-only probes for a dedicated solver
  Python environment; CLI tools such as Gmsh are still detected through the
  current `PATH`.
- No external LLM is called by default.
- Elmer Level 3 remains deferred.

## Drift Guard

`scripts/check_backend_evidence_invariants.py` checks that these preview
boundaries remain aligned with release readiness docs, optional solver evidence
records, API fixture manifests, and publication state. The checker is
local-only and does not execute solvers, upload packages, create tags, or create
releases.

`scripts/check_api_surface_classification.py` adds an API contract drift guard:
preview `/api/*` endpoints must be classified in
`docs/public_contract_manifest.json`, and classification does not promote them
into the frozen v1.0 public contract.

## Packaging and Dependency Boundary

The preview boundary also applies to package metadata and dependencies:

- `docs/dependency_boundary_policy.md` keeps external solvers, external LLMs,
  proprietary solvers, and frontend packages outside default Python
  dependencies.
- `docs/pypi_metadata_readiness_audit.md` keeps PyPI readiness separate from
  PyPI publication approval.
- `docs/license_and_attribution_audit.md` records license/attribution scope
  without bundling optional solver packages.
- `python scripts/audit_packaging_metadata.py` and
  `python scripts/audit_package_contents.py` are local-only audits and do not
  upload, tag, release, run solvers, or assert production-grade validation.
- `docs/runtime_compatibility_matrix.md`,
  `docs/clean_install_matrix.md`, `python scripts/audit_runtime_environment.py`,
  and `scripts/audit_clean_install_matrix.sh` add runtime and clean-install
  readiness evidence without upload, tag/release creation, solver execution,
  frontend installation by default, production-grade validation, formal
  convergence proof, or optical correctness claims.
