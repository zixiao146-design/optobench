# Requirement Intake

Requirement intake is a preview, local-first design-assist surface for turning
free-form optical design or simulation requests into structured draft fields,
missing-input questions, material references, and local grounding evidence.

It is not a release gate, not a solver execution path, and not a physical
correctness claim.

## Default Behavior

- The deterministic parser runs first and does not call an external LLM.
- Local RAG grounding is lexical and local by default.
- `external_llm_called=false` by default.
- `external_solver_executed=false` by default.
- `upload_performed=false` by default.
- Tag and release actions are disabled.

The parser recognizes common English and Chinese optical phrases, including
wavelength units such as `nm`, `um`, `micron`, `微米`, and `纳米`; material
mentions such as silicon, SiO2, silica, Au, Ag, TiO2, glass, air, and water;
solver hints such as Meep, MPB, Gmsh, Elmer, Optiland, FDTD, FEM, and ray
tracing; and application hints such as waveguide, thin film, AR coating, fiber
coupling, polarization, plasmonics, nanoparticle, photonic crystal, lens, and
metasurface.

## Outputs

The intake result includes:

- extracted constraints with `confirmed`, `inferred`, `missing`, or
  `ambiguous` status;
- material references with provenance and `user_must_verify=true`;
- missing inputs and recommended questions;
- retrieved local context when `use_rag=true`;
- LLM suggestions only when an explicitly enabled provider is available;
- conflicts between deterministic extraction, user materials, and LLM
  suggestions;
- draft optical spec fields marked as proposed.

LLM output is always draft/proposed/inferred. It is never marked as confirmed
and cannot silently overwrite deterministic constraints.

## API and CLI

- `POST /api/requirements/intake`
- `optical-spec requirement-intake --text "..." --json`

## Agent Studio Phase 2

Agent Studio now includes a Requirement Intake / 需求输入 workspace for this
preview surface. The workspace accepts English or Chinese requirement text,
defaults to `use_external_llm=false`, and displays extracted constraints,
material references, missing inputs, recommended questions, local RAG context,
draft optical spec fields, confidence, conflicts, safety flags, and raw JSON.

The UI labels these outputs as draft/preview. Local RAG context is grounding
evidence, not a correctness proof. The workspace has no solver execution,
upload, tag, or release controls.

`--use-external-llm` and `use_external_llm=true` are opt-in requests only. They
still do not call a provider unless `OSA_ENABLE_EXTERNAL_LLM=1`, provider
configuration is enabled, and the configured API key environment variable is
present.

## Boundaries

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
- No external solver is run by default.
- No external LLM is called by default.
- No upload, tag, or release action is performed.
