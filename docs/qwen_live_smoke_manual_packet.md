# Qwen / DashScope Live Smoke Manual Packet

This is a maintainer manual operation packet. Codex / automation must not run
these commands.
Codex / automation must not run these commands.

## Manual Preflight Checklist

- [ ] Explicit approval phrase recorded:
  `I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake.`
- [ ] Working tree clean.
- [ ] Package version is `0.9.0rc9`.
- [ ] No TestPyPI/PyPI approval is implied.
- [ ] No solver opt-in variables are set.
- [ ] API key is only in environment.
- [ ] Prompt reviewed and redacted.
- [ ] User material details excluded unless explicitly intended.

## Manual Maintainer Commands, Do Not Run From Automation

```bash
export OSA_ENABLE_EXTERNAL_LLM=1
export OSA_LLM_PROVIDER=qwen_dashscope
export OSA_LLM_MODEL=<model-name>
export OSA_LLM_BASE_URL=<openai-compatible-base-url>
export OSA_LLM_API_KEY_ENV=DASHSCOPE_API_KEY
export DASHSCOPE_API_KEY=<secret>

python3.11 scripts/run_qwen_live_smoke.py \
  --approval-phrase "I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake." \
  --text "Design a Si waveguide at 1550 nm with SiO2 cladding. Ask missing simulation questions." \
  --output validation/llm/qwen_live_smoke_<date>.json \
  --markdown-output validation/llm/qwen_live_smoke_<date>.md
```

The placeholder `<secret>` must never be replaced in committed docs, fixtures,
tests, logs, or workflow output.

## Local Non-network Checks

These checks are safe for Codex / automation because they do not contact
Qwen/DashScope, do not require an API key, and write only temporary redacted
evidence when an output path is provided.

```bash
python3.11 scripts/run_qwen_live_smoke.py \
  --dry-run \
  --json \
  --text "Design a Si waveguide at 1550 nm with SiO2 cladding. Ask missing simulation questions."

python3.11 scripts/run_qwen_live_smoke.py \
  --mock \
  --text "Design a Si waveguide at 1550 nm with SiO2 cladding. Ask missing simulation questions." \
  --output /tmp/qwen_live_smoke_mock.json \
  --markdown-output /tmp/qwen_live_smoke_mock.md
```

The mock path is local-only. Any suggestion it returns is `proposed` and not
confirmed, and `network_call_performed` must remain `false`.

## Expected Scope

The future manual result can only establish provider connectivity and response
format. It is not optical correctness evidence, not solver validation, not
production-grade physical validation, and not a release/upload action.
