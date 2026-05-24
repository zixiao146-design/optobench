"""CLI/API parity documentation checks."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_cli_api_parity_doc_maps_major_cli_surface_to_api():
    path = ROOT / "docs" / "cli_api_parity.md"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    required = [
        "optical-spec --help",
        "GET /api/health",
        "GET /api/version",
        "adapter-list --json",
        "GET /api/adapters",
        "GET /api/schema",
        "POST /api/parse",
        "POST /api/validate",
        "POST /api/workflow-plan",
        "POST /api/adapter-preview",
        "POST /api/requirements/intake",
        "POST /api/requirements/review",
        "POST /api/materials/user-library/validate",
        "POST /api/materials/user-library/merge",
        "POST /api/rag/search",
        "GET /api/llm/providers",
        "POST /api/agent-session",
        "command-center task session",
        "External solvers are not run by default",
        "External LLM access is not required by default",
        "Proprietary solvers are not required by default",
        "Production-grade physical validation is not claimed",
        "Formal convergence proof is not claimed",
        "implemented local MVP lives under `frontend/`",
        "frontend MVP uses this API as its backend surface",
        "does not shell out",
        "without uploading, publishing",
        "creating tags, or creating releases",
        "docs/frontend_mvp_runbook.md",
        "docs/frontend_mvp_qa_checklist.md",
        "scripts/smoke_frontend_mvp.sh",
        "Demo fixture mode is not live validation",
        "src/optical_spec_agent/api/models.py",
        "examples/api/",
        "api_contract_version",
        "frontend-readiness / candidate API",
        "docs/api_versioning_policy.md",
        "docs/api_request_validation_contract.md",
        "docs/api_migration_notes.md",
        "docs/api_local_launch_guide.md",
        "docs/frontend_handoff_spec.md",
        "docs/api_curl_examples.md",
        "scripts/smoke_agent_api.sh",
        "scripts/check_api_fixtures.py",
        "optical-spec requirement-intake --json",
        "optical-spec requirement-review --json",
        "optical-spec material-validate --json",
        "optical-spec rag-search --json",
        "optical-spec llm-providers --json",
        "user_must_verify=true",
        "not a correctness proof",
        "no API keys returned",
    ]
    for phrase in required:
        assert phrase in text
