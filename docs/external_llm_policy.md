# External LLM Policy

External LLM access is not required by default.

Current package version: `0.9.0rc9`. Current public GitHub prerelease page:
`v0.9.0rc9`. PyPI remains unpublished, TestPyPI contains only the
`0.9.0rc6.dev0` development package, and TestPyPI/PyPI uploads remain not
approved.

## Default behavior

- The rule parser remains available as the offline default.
- The mock LLM provider is deterministic and local.
- Requirement intake uses deterministic parsing and local lexical grounding by
  default.
- Default tests must not require network LLM calls.
- Default CI must not require external LLM credentials.
- `external_llm_called=false` is the default for API and CLI preview flows.

## Optional LLM-assisted parsing

LLM-assisted parsing is optional. Any future external provider integration
should:

- Be disabled by default.
- Require explicit provider selection.
- Require `OSA_ENABLE_EXTERNAL_LLM=1` before any external call.
- Read API keys only from environment variables and never print, store, or
  return them.
- Fail clearly when credentials or providers are unavailable.
- Preserve deterministic mock-provider tests.
- Pass all LLM output through schema normalization, Pydantic validation,
  SpecValidator, provenance logging, and benchmark evaluation.

The rc9+1 provider scaffold includes an OpenAI-compatible profile for future
Qwen/DashScope integration. It is documented in
[`qwen_dashscope_provider.md`](qwen_dashscope_provider.md). The scaffold does
not add an external LLM SDK to default dependencies and tests must mock any
provider transport.

## Agent Studio Phase 2

Agent Studio includes an LLM Provider Status panel and a default-off
Requirement Intake checkbox for `use_external_llm`. Provider status is metadata
only: it may show provider names, configured model names, enabled flags,
required environment-variable names, and warnings. It must not show API key
values and must not trigger a provider call.

Checking `use_external_llm` only sends an opt-in request to the local backend;
the backend still refuses external calls unless `OSA_ENABLE_EXTERNAL_LLM=1`,
provider configuration is enabled, and the configured API key environment
variable is present. The default UI fixture and default API result keep
`external_llm_called=false`.

## rc9+1 Phase 3a Prompt / Audit Hardening

Phase 3a adds prompt construction, deterministic redaction, LLM call audit
metadata, and a local `mock_openai_compatible` provider for tests and preview
fixtures. This is not real external LLM integration. It does not access the
network, does not require a real API key, and does not add an external LLM SDK
to default dependencies.

Requirement intake now returns `prompt_policy_version`, `llm_call_audit`, and a
redacted prompt preview when an external LLM request is made or audited. Raw API
key values must never be returned. User material details are excluded from the
LLM prompt by default and may appear only after explicit opt-in, still marked
`user_must_verify=true`. LLM suggestions are proposed / not confirmed and
cannot overwrite deterministic constraints.

## rc9+1 Phase 3b Manual Qwen Live Smoke Gate

Phase 3b prepares a manual-only Qwen/DashScope live-smoke gate for future
maintainer use. The gate is documented in
[`qwen_live_smoke_gate.md`](qwen_live_smoke_gate.md), the maintainer command
packet is [`qwen_live_smoke_manual_packet.md`](qwen_live_smoke_manual_packet.md),
and the future evidence template is
[`qwen_live_smoke_verification_template.md`](qwen_live_smoke_verification_template.md).

The live smoke is not approved by default. Codex / automation must not run it,
and CI, pytest, `make check`, quality gates, and the readiness suite must not
call Qwen/DashScope. A future maintainer run requires the exact approval phrase
recorded in the gate document plus temporary environment variables. API key
values must never be committed, printed, logged, returned, stored, or included
in fixtures. A successful live smoke would be provider connectivity /
response-format evidence only; it is not physical validation, solver
validation, optical correctness, or a formal convergence proof.
CI, pytest, `make check`, quality gates, and the readiness suite must not call Qwen/DashScope.

## Token and log safety

- Do not print, commit, or store provider tokens.
- Do not include secrets in prompts, parser reports, benchmark reports, or
  workflow artifacts.
- Redact sensitive input before logging if external providers are enabled.
- Prefer short-lived, least-privilege credentials.
- Do not send user material libraries to an external LLM unless a future user
  flow explicitly opts in.

## Expected failure modes

- Unsupported provider: clean error.
- Missing credentials: clean error.
- Malformed LLM output: repair/fallback path or visible parser error.
- Prompt injection attempt: schema contract still wins.

External LLM output is candidate extraction only; it is not physical validation.
It is draft/proposed/inferred assistance and is not confirmed evidence, a
formal convergence proof, or an optical correctness claim.
