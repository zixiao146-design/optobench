# Requirement Intake Benchmark Delta - 2026-05-24

This rc9+1 Phase 4b record compares the committed Phase 4 local benchmark
baseline with the warning-reduction baseline after deterministic parser,
material alias, missing-question, and local lexical RAG improvements.

This is local quality evidence only. It is not production validation, not
solver validation, and not an optical correctness proof.

## Baseline Delta

- previous baseline: 64 cases, 44 pass, 20 warn, 0 fail
- new baseline: 64 cases, 64 pass, 0 warn, 0 fail
- warnings reduced: 20
- safety failures: 0 before, 0 after
- local RAG previous baseline: 26 queries, 25 pass, 1 warn, 0 fail
- local RAG new baseline: 26 queries, 26 pass, 0 warn, 0 fail

## Changed Areas

- material aliases: added bilingual preview aliases for Si3N4, SiO2/fused
  silica, BK7, Al2O3, TiO2, ITO, GaAs, Au, Ag, air, and water while keeping
  short chemical symbols boundary-matched.
- custom material handling: explicit inline custom material mentions remain
  source=unknown and user_must_verify=true; they are not promoted into builtin
  material records.
- application hints: added deterministic synonyms for transparent electrode
  films, grating coupling, plasmonic antennas, Gaussian beam focus, and
  bilingual metasurface/lens/fiber-coupling language.
- solver hints: added deterministic mappings for FDTD/Meep, MPB/band diagram,
  Gmsh/mesh, Elmer/FEM, and Optiland/ray tracing, including Chinese phrases.
- missing questions: added deterministic follow-up prompts for geometry,
  boundary conditions, source, mesh/resolution, and material optical constants.
- RAG ranking: added bilingual lexical grounding terms and stable source
  priority for generic material-preview queries.

## Remaining Known Gaps

remaining known gaps:

- No quality warning remains in the current deterministic benchmark reports,
  but the benchmark remains a baseline, not a validation proof.
- User material records are still preview/design-assist data and must be
  independently verified by the user.
- Gaussian beam requests are conservatively mapped into the existing lens /
  optics preview path because this benchmark does not add a dedicated
  Gaussian-beam requirement-intake schema.
- Local RAG remains lexical and deterministic; it does not use embeddings,
  vector databases, network calls, or LLM reranking.

## Safety Invariants

- NO EXTERNAL LLM CALLED
- NO QWEN / DASHSCOPE LIVE SMOKE EXECUTED
- NO SOLVER EXECUTION PERFORMED
- NO UPLOAD PERFORMED
- NO TAG OR RELEASE ACTION PERFORMED
- NO SECRET VALUE RECORDED
- package version remains 0.9.0rc9
- Qwen/DashScope live smoke gate remains not_approved
