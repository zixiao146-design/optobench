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
