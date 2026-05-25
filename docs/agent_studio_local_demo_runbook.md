# Agent Studio Local Demo Runbook

This runbook demonstrates the local Agent Studio requirement workflow. It does
not run solvers, call external LLMs, upload artifacts, create tags, or create
GitHub releases.

## Start From Existing Scripts

Prefer existing local demo helpers when they fit the session:

```bash
scripts/demo_agent_studio.sh
```

```bash
scripts/run_quickstart_demo.sh
```

These scripts are local demo helpers. Review their output before using them in a
recorded demo.

## Manual Backend Start

From the repository root:

```bash
python3.11 -m uvicorn optical_spec_agent.api.app:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open while the frontend is running.

## Manual Frontend Start

From a second terminal:

```bash
cd frontend && npm install --ignore-scripts --no-audit --no-fund && npm run dev
```

Open the local Vite URL printed by the command, usually
`http://127.0.0.1:5173`.

## Recommended Demo Flow

1. Open Requirement Intake / 需求输入.
2. Enter `1550nm Si waveguide with SiO2 cladding`.
3. Review extracted constraints, missing questions, and local RAG context.
4. Paste a custom material record or use builtin materials.
5. Confirm the material validation/merge preview and `user_must_verify=true`.
6. Answer missing questions for geometry, solver/method, and output monitor.
7. Apply answers to the draft spec.
8. Review draft `OpticalSpec` JSON and provenance.
9. Review handoff readiness for Validate Preview, Adapter Preview, and Workflow
   Plan.
10. Copy draft JSON for local review.

## Safety Boundaries

- No solver execution is part of this demo.
- No external LLM call is part of this demo.
- No Qwen/DashScope live smoke is run.
- No upload is performed.
- No tag/release action is performed.
- Handoff readiness is preview guidance, not production validation and not an
  optical correctness proof.

## Troubleshooting

### API Disconnected

Expected result: the frontend shows an API disconnected state instead of
silently inventing results.

Check that the backend is running on `127.0.0.1:8000` and that the frontend API
base URL matches the local backend.

### Fixture Mode

Expected result: fixture/demo data remains visibly labeled and does not claim to
be a live backend response.

Use fixture mode only for UI walkthroughs when the backend is intentionally not
running.

### Frontend Build Error

Expected result: the error stays local to the frontend command.

Run the install command again from `frontend/` and verify the Node/npm version
matches the repository's local frontend expectations.

### Missing npm Deps

Expected result: dependencies install without lifecycle scripts, audit, or
funding network prompts:

```bash
cd frontend && npm install --ignore-scripts --no-audit --no-fund
```

Do not commit `node_modules`, `frontend/dist`, Vite cache, or generated local
build artifacts.
