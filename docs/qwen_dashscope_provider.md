# Qwen / DashScope Provider Scaffold

The Qwen / DashScope provider is currently an opt-in, OpenAI-compatible
configuration scaffold. It does not perform network calls by default and it
does not add any external LLM SDK to default dependencies.

## Configuration Profile

Example environment variable names:

```bash
OSA_ENABLE_EXTERNAL_LLM=1
OSA_LLM_PROVIDER=qwen_dashscope
OSA_LLM_MODEL=<model-name>
OSA_LLM_BASE_URL=<openai-compatible-base-url>
OSA_LLM_API_KEY_ENV=DASHSCOPE_API_KEY
DASHSCOPE_API_KEY=<secret-from-env>
```

The example intentionally uses placeholders. Do not write real API keys into
code, fixtures, tests, docs, logs, or workflow output.

## Behavior

- Default provider: `none`.
- Default call state: `external_llm_called=false`.
- If `use_external_llm=true` but `OSA_ENABLE_EXTERNAL_LLM=1` is not set, no
  provider is called and a warning is returned.
- If `OSA_ENABLE_EXTERNAL_LLM=1` is set but the configured API key environment
  variable is missing, no provider is called and a warning is returned.
- If a provider integration is unavailable, the intake result returns warnings
  rather than failing the whole request.

Any future Qwen/DashScope call must be explicit, mocked in tests, and treated
as draft/proposed/inferred assistance only.

## Agent Studio Phase 2

The frontend may display Qwen/DashScope as an OpenAI-compatible opt-in provider
scaffold in the LLM Provider Status panel. The panel displays provider metadata
and required environment-variable names only. It does not display API key
values, does not require the OpenAI SDK, and does not call Qwen/DashScope.

## rc9+1 Phase 3a

Qwen/DashScope remains an OpenAI-compatible opt-in scaffold. Phase 3a adds
prompt redaction, audit metadata, and a deterministic `mock_openai_compatible`
transport for local tests. The mock transport can produce proposed suggestions
without network access. Real Qwen/DashScope calls remain blocked unless a
future approved integration supplies a transport, `OSA_ENABLE_EXTERNAL_LLM=1`,
provider configuration, and an API key environment variable.

## rc9+1 Phase 3b Manual Live Smoke Gate

Phase 3b adds a manual-only live-smoke gate for a future maintainer-run
Qwen/DashScope connectivity check. The gate is
[`qwen_live_smoke_gate.md`](qwen_live_smoke_gate.md), the maintainer command
packet is [`qwen_live_smoke_manual_packet.md`](qwen_live_smoke_manual_packet.md),
and the future redacted evidence template is
[`qwen_live_smoke_verification_template.md`](qwen_live_smoke_verification_template.md).

The live smoke remains not approved by default and is not wired into CI,
pytest, `make check`, the readiness suite, Agent Studio, or default API/CLI
flows. Codex / automation must not run it. Any future maintainer run must use
the exact approval phrase, temporary environment variables, and redacted
evidence only. The result scope is provider connectivity / response-format
smoke evidence, not optical correctness or validation evidence.

## Boundaries

- External LLM access is opt-in and disabled by default.
- API keys are read from environment variables only and are never returned.
- User materials are not sent to an external LLM unless a future user flow
  explicitly opts in.
- LLM output is not confirmed evidence.
- No solver execution, upload, tag, or release action is authorized.
