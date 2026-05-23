# Agent Studio Frontend MVP QA Checklist

## Current Status

- Current GitHub Release/prerelease: v0.9.0rc9
- Current package version: `0.9.0rc9`
- API contract version: 0.1
- Frontend MVP: implemented under `frontend/`
- PyPI: not published
- v0.9.0rc9 tag: manually created and verified
- GitHub Release v0.9.0rc9: manually created and verified
- v1.0.0 tag: not created

## Local Demo Readiness

- Start the Local Agent API with `python -m uvicorn optical_spec_agent.api.app:app --reload --host 127.0.0.1 --port 8000`.
- Start the frontend with `cd frontend && npm run dev`.
- Confirm Dashboard loads live health, version, readiness, and recommended next actions.
- Confirm every page remains navigable if the API is disconnected.
- Confirm demo fixture mode is visibly labeled as not live validation.
- Confirm Requirement Intake / 需求输入 can submit local intake requests,
  validate/merge user materials, run local RAG search, and display provider
  metadata without API key values.
- Confirm Requirement Intake shows LLM opt-in confirmation, redacted prompt
  preview language, audit metadata, proposed / not confirmed suggestion labels,
  and default-off user-material-details prompt inclusion.
- Confirm fixture loading buttons fill forms without calling the API until the
  user submits.
- Confirm Dashboard and System Status show the API mode indicator and API base
  URL.
- Confirm API disconnected state does not imply solver execution, external LLM calls, publication, tags, or releases.

## UX States

- Loading state appears while API requests are pending.
- Empty state appears before parse, validate, workflow, or preview actions are run.
- Error state appears for invalid JSON or API error responses.
- API disconnected notice appears when the local API cannot be reached.
- API mode indicator distinguishes API connected, API disconnected, and demo
  fixture mode.
- Diagnostics panels show warnings, missing fields, assumptions, and
  limitations without hiding them.
- Recommended next actions are visible when returned by the API.
- Buttons are disabled while the matching action is loading.
- Status and error regions use `aria-live`.

## Safety Boundaries

- No solver is executed by default.
- No external LLM is called by default.
- Preview artifacts are not production-grade physical validation.
- Formal convergence proof is not claimed.
- This UI does not control PyPI/TestPyPI publication or GitHub releases.
- No PyPI/TestPyPI upload buttons are present.
- No tag/release buttons are present.
- Requirement Intake defaults to `use_external_llm=false`.
- Requirement Intake shows `external_llm_called=false`,
  `external_solver_executed=false`, and `upload_performed=false` by default.
- User material records show `user_must_verify=true`.
- Local RAG grounding is retrieval evidence, not a correctness proof.
- LLM provider status must not display API key values.

## Accessibility Basics

- Pages use semantic headings.
- Textareas, selects, and action buttons have accessible labels.
- Loading, error, and API disconnected states are announced through status or alert regions.
- Controls that are waiting on a request are disabled.
- JSON panels remain scrollable without overlapping adjacent content.

## Verification

- `python scripts/check_api_fixtures.py`
- `./scripts/smoke_agent_api.sh`
- `./scripts/smoke_frontend_mvp.sh`
- `./scripts/demo_agent_studio.sh` for local demo readiness/default smoke mode.
- Optional/manual: `./scripts/smoke_frontend_visual.sh`
- `python -m pytest`
- `python -m build`
- `make check`
- `./scripts/run_quality_gates.sh`
- Playwright visual smoke plan: `docs/frontend_visual_smoke_plan.md`
- Playwright visual smoke runbook: `docs/frontend_visual_smoke_runbook.md`

## Generated Artifacts

- Do not commit `node_modules`.
- Do not commit `frontend/dist`.
- Do not commit `frontend/build`.
- Do not commit `frontend/test-results`.
- Do not commit `frontend/playwright-report`.
- Do not commit Python `dist/`, `build/`, egg-info, cache, or temporary venv artifacts.
- Keep `docs/agent_studio_demo_runbook.md`,
  `docs/agent_studio_demo_checklist.md`,
  `docs/agent_studio_demo_storyboard.md`, and
  `docs/agent_studio_demo_troubleshooting.md` aligned with the current MVP.
- Record maintainer demo observations in `docs/agent_studio_demo_feedback.md`.
- Track prioritized follow-up work in `docs/frontend_hardening_backlog.md`.
- Review first-run onboarding in `docs/quickstart.md` and
  `docs/quickstart.zh-CN.md`.
- Run `./scripts/bootstrap_demo_env.sh` and `./scripts/run_quickstart_demo.sh`
  for quickstart rehearsal when Node/npm are available.
- Confirm the guided demo panel and quickstart completion checklist are visible
  on Dashboard / Readiness.
- Confirm the Chinese step-by-step tutorial is visible on Dashboard / Readiness
  when the UI is switched to 中文.
- Confirm `docs/agent_studio_chinese_guided_tutorial.md` and
  `docs/frontend_chinese_terminology.md` are linked from the docs index.
- Confirm the real maintainer feedback in `docs/agent_studio_demo_feedback.md`
  is recorded without inventing page-by-page details.
