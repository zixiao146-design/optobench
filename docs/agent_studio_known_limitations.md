# Agent Studio Known Limitations

This document records known limitations for local Agent Studio product
acceptance. It is not production validation and not an optical correctness
proof.

## Current Limitations

- Draft `OpticalSpec` exports may remain incomplete after review. Missing
  fields must stay visible instead of being fabricated.
- Handoff readiness is preview guidance for Validate Preview, Adapter Preview,
  and Workflow Plan paths. It is not solver evidence.
- Adapter preview compatibility is limited. Some drafts are expected to remain
  `warn`, `blocked`, or `not_applicable`.
- Optiland/lens surfaces still need a more complete schema before stronger
  lens preview coverage can be claimed.
- Meep scaffold preview may need source, gap, geometry, or monitor fields for
  richer handoff readiness.
- User material records must be verified by the user. `user_must_verify=true`
  remains part of the material workflow.
- Local RAG is lexical-only. It provides grounding snippets, not physical
  validation or a correctness proof.
- Qwen/DashScope live smoke is not approved and is not part of this acceptance
  pack.
- No solver execution runs by default.
- PyPI/TestPyPI publication has not been approved for this phase and is not
  performed by Agent Studio acceptance checks.

## Next Improvements

- Improve specific adapter preview bridges while keeping honest
  `warn`/`blocked` readiness states.
- Add more acceptance scenarios for lens/optiland, fiber coupling, metasurface,
  material conflicts, and multilingual follow-up answers.
- Optionally add screenshots or a short manual demo video after maintainer
  approval.
- Run future Qwen/DashScope live smoke only after explicit maintainer approval,
  with redacted evidence and no committed raw live-smoke output.
- Consider optional user workspace persistence for local demo sessions and
  repeatable acceptance walkthroughs.

## Boundary

- No production-grade physical validation is claimed.
- No production-grade solver validation is claimed.
- No formal convergence proof is claimed.
- No optical correctness claim is made.
- No solver execution, external LLM call, upload, or tag/release action is part
  of this acceptance pack.
