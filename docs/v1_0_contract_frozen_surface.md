# v1.0 Contract Frozen Surface

This document lists the public surface approved for the v1.0 public contract
freeze.

- Status: maintainer-approved
- Approval date: 2026-05-16
- Freeze baseline commit: 6e7ddf9c1811685c12db16bffb55cd76455267fe
- PyPI published: no
- PyPI publication approval: not granted
- v1.0.0 released: no

| Area | Frozen item | Evidence/tests | Notes |
|---|---|---|---|
| CLI | CLI command names | `docs/cli_contract.md`, `tests/test_cli_contract.py`, `tests/test_documented_cli_examples.py` | The documented command names are frozen. |
| CLI | CLI examples | `docs/offline_user_journey.md`, `examples/`, `tests/test_documented_cli_examples.py` | Examples remain no-network and no-default-solver. |
| Schema | Schema fields | `docs/schema_contract.md`, `tests/test_schema_contract.py`, `tests/test_public_contract_manifest.py` | Public schema fields are frozen; undocumented internals may still evolve. |
| Adapters | Adapter registry names | `docs/adapter_support_matrix.md`, `tests/test_adapter_registry.py`, `tests/test_adapter_cli_contract.py` | `meep`, `mpb`, `gmsh`, `elmer`, and `optiland` are frozen registry names. |
| Adapter JSON | `adapter-list --json` shape | `docs/cli_contract.md`, `tests/test_cli_contract.py`, `tests/test_adapter_cli_contract.py` | Top-level JSON shape is frozen. |
| Workflow | `workflow-plan --json` keys | `docs/workflow_preview_contract.md`, `tests/test_workflow_preview_contract.py` | Public top-level keys are frozen; implementation internals remain preview. |
| Examples | Examples manifest | `examples/examples_manifest.json`, `tests/test_examples_manifest.py` | Manifest paths and no-network/no-solver/no-LLM/no-proprietary guarantees are frozen. |
| Package metadata | Project name, version semantics, console script | `pyproject.toml`, `docs/packaging_gate.md`, `tests/test_packaging_gate.py` | Package metadata semantics are frozen for the RC flow; PyPI is not published. |
| Default execution guarantees | No-default solver/LLM/proprietary guarantees | `docs/validation_boundary.md`, `docs/external_solver_policy.md`, `docs/external_llm_policy.md`, `docs/proprietary_solver_policy.md` | External solvers, external LLMs, and proprietary solvers are not default dependencies. |

The approved freeze does not include generated adapter internals, workflow
implementation internals, optional solver validation internals, production-grade
physical validation, formal convergence proof, or Elmer Level 3 validation.

## rc9 API Classification Boundary

Post-freeze `/api/*` endpoints are classified in
`docs/api_surface_classification.md` and guarded by
`scripts/check_api_surface_classification.py`. They are candidate-stable,
preview, or maintainer-governance surfaces unless a separate maintainer decision
promotes them. The frozen contract remains narrower and explicit.
Promotion into this frozen surface must follow
`docs/api_contract_promotion_workflow.md` and requires explicit maintainer
approval, API version review, backwards-compatibility review, and release notes.

## Frozen Surface Compatibility Guard

The frozen surface is now machine-checked by
`scripts/check_v1_0_frozen_surface_compatibility.py` using fixtures in
`examples/public_contract/` and the public contract manifest. A future v1.0.0
release must pass this guard. Preview APIs, maintainer-governance endpoints,
raw solver artifacts, optional solver execution output details, and frontend
layout are not part of the frozen surface unless explicitly promoted.
