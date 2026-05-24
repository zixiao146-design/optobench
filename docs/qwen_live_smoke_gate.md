# Qwen / DashScope Live Smoke Gate

This is a manual-only approval gate for a future Qwen / DashScope live smoke.
It is not a default product path and it is not approval to run the smoke now.

## Current Status

- Qwen live smoke is not approved by default.
- Codex / automation must not run the live smoke.
- CI must not run the live smoke.
- pytest must not run the live smoke by default.
- readiness suite must not call Qwen/DashScope.
- API key must come only from an environment variable.
- API key must never be committed, printed, logged, returned, or stored.
- Live smoke result is provider connectivity evidence only.
- Live smoke result is response-format evidence only.
- Live smoke result is not physical validation.
- Live smoke result is not solver validation.
- Live smoke result is not optical correctness evidence.

## Required Approval Phrase

Future maintainer manual live smoke requires this exact phrase:

```text
I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake.
```

No such approval is recorded by this gate.

## Required Manual Environment

The future maintainer manual run must use a temporary shell/session
environment:

```bash
export OSA_ENABLE_EXTERNAL_LLM=1
export OSA_LLM_PROVIDER=qwen_dashscope
export OSA_LLM_MODEL=<model-name>
export OSA_LLM_BASE_URL=<openai-compatible-base-url>
export OSA_LLM_API_KEY_ENV=DASHSCOPE_API_KEY
export DASHSCOPE_API_KEY=<secret>
```

Do not put the `DASHSCOPE_API_KEY` value in shell history if avoidable.
Prefer a temporary shell/session environment and clear it after the manual
smoke.

## Prompt Boundary

The live-smoke prompt must be minimal and redacted. It must use the existing
Phase 3a prompt builder, redaction, and audit metadata. User material details
are excluded by default. Do not include private user material details unless
that is separately and explicitly intended by the maintainer.

## Non-Claims

- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
- No upload, tag, or release action is authorized.
