import json
from pathlib import Path

from fastapi.testclient import TestClient

from optical_spec_agent.api.app import app


ROOT = Path(__file__).resolve().parents[1]


def _assert_preview_safe(payload: dict) -> None:
    assert payload["external_solver_executed"] is False
    assert payload["production_grade_validation_claimed"] is False
    assert payload["formal_convergence_proof_claimed"] is False


def test_requirement_intake_api_defaults_to_no_external_llm():
    client = TestClient(app)
    response = client.post(
        "/api/requirements/intake",
        json={"text": "Design a Si waveguide at 1550 nm with SiO2 cladding."},
    )

    assert response.status_code == 200
    payload = response.json()
    _assert_preview_safe(payload)
    assert payload["external_llm_called"] is False
    assert payload["upload_performed"] is False
    assert payload["prompt_policy_version"] == "requirement_intake_llm_prompt.v0.1"
    assert payload["llm_call_audit"]["blocked_reason"] == "not_requested"
    assert payload["intake"]["safety_flags"]["external_solver_executed"] is False
    assert payload["intake"]["draft_optical_spec_fields"]["draft_status"] == "proposed"


def test_requirement_intake_api_use_external_llm_without_env_warns(monkeypatch):
    monkeypatch.delenv("OSA_ENABLE_EXTERNAL_LLM", raising=False)
    client = TestClient(app)
    response = client.post(
        "/api/requirements/intake",
        json={
            "text": "Design a Si waveguide at 1550 nm.",
            "use_external_llm": True,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["external_llm_called"] is False
    assert "sk-" not in response.text.lower()
    assert payload["llm_call_audit"]["blocked_reason"] == "environment_gate_disabled"
    assert payload["redacted_prompt_preview"]
    assert any("OSA_ENABLE_EXTERNAL_LLM=1" in item for item in payload["recommended_next_actions"])


def test_requirement_intake_api_mock_provider_returns_audit_without_network(monkeypatch):
    monkeypatch.setenv("OSA_ENABLE_EXTERNAL_LLM", "1")
    client = TestClient(app)
    response = client.post(
        "/api/requirements/intake",
        json={
            "text": "Design a Si waveguide at 1550 nm.",
            "use_external_llm": True,
            "llm_provider": "mock_openai_compatible",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["external_llm_called"] is True
    assert payload["llm_call_audit"]["output_status"] == "mocked"
    assert payload["llm_call_audit"]["network_call_performed"] is False
    assert payload["llm_suggestions"][0]["status"] == "proposed"
    assert payload["llm_suggestions"][0]["confirmed"] is False
    assert "sk-" not in response.text.lower()


def test_requirement_intake_mock_fixture_records_proposed_no_network_output():
    fixture = json.loads(
        (ROOT / "examples" / "api" / "requirement_intake_llm_mock_response.json").read_text(encoding="utf-8")
    )

    assert fixture["external_llm_called"] is True
    assert fixture["llm_call_audit"]["provider"] == "mock_openai_compatible"
    assert fixture["llm_call_audit"]["network_call_performed"] is False
    assert fixture["llm_suggestions"][0]["status"] == "proposed"
    assert fixture["llm_suggestions"][0]["confirmed"] is False
    assert "sk-" not in json.dumps(fixture)


def test_user_material_api_validate_and_merge_are_user_must_verify():
    client = TestClient(app)
    request = {
        "format": "json",
        "payload": {
            "materials": [
                {"name": "SiO2", "aliases": ["silica"], "n": 1.46},
            ]
        },
    }

    validate = client.post("/api/materials/user-library/validate", json=request)
    assert validate.status_code == 200
    validate_payload = validate.json()
    _assert_preview_safe(validate_payload)
    assert validate_payload["records"][0]["user_must_verify"] is True

    merge = client.post("/api/materials/user-library/merge", json=request)
    assert merge.status_code == 200
    merge_payload = merge.json()
    _assert_preview_safe(merge_payload)
    assert merge_payload["conflicts"]
    assert merge_payload["upload_performed"] is False


def test_rag_and_llm_provider_api_are_local_and_do_not_leak_keys():
    client = TestClient(app)

    rag = client.post("/api/rag/search", json={"query": "SiO2 waveguide", "top_k": 2})
    assert rag.status_code == 200
    rag_payload = rag.json()
    _assert_preview_safe(rag_payload)
    assert rag_payload["contexts"]
    assert rag_payload["external_llm_called"] is False

    providers = client.get("/api/llm/providers")
    assert providers.status_code == 200
    text = providers.text
    assert "secret" not in text.lower()
    payload = providers.json()
    assert payload["external_llm_called"] is False
    assert payload["api_key_returned"] is False
    providers_dump = str(payload["providers"])
    assert "qwen_dashscope" in providers_dump
    assert "mock_openai_compatible" in providers_dump
