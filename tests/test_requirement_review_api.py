from fastapi.testclient import TestClient

from optical_spec_agent.api.app import app


def _intake_payload(client: TestClient) -> dict:
    response = client.post(
        "/api/requirements/intake",
        json={"text": "Design a Si waveguide at 1550 nm with SiO2 cladding."},
    )
    assert response.status_code == 200
    return response.json()["intake"]


def test_requirement_review_api_returns_incomplete_draft_with_warnings():
    client = TestClient(app)
    response = client.post(
        "/api/requirements/review",
        json={
            "intake_result": _intake_payload(client),
            "answers": [
                {
                    "question_id": "missing:geometry_or_dimensions",
                    "field_name": "geometry_or_dimensions",
                    "value": "core width 500 nm, height 220 nm",
                    "status": "user_provided",
                }
            ],
            "target_adapter": "meep",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "needs_review"
    assert payload["draft_status"] == "needs_review"
    assert payload["external_llm_called"] is False
    assert payload["new_external_llm_call_performed"] is False
    assert payload["external_solver_executed"] is False
    assert payload["upload_performed"] is False
    assert payload["tag_or_release_action_performed"] is False
    assert payload["optical_correctness_claimed"] is False
    assert payload["validation_preview"]["warnings"]
    assert payload["validation_preview"]["missing_fields"]
    assert payload["validation_preview"]["production_ready"] is False
    assert payload["validation_preview"]["solver_ready"] is False
    assert payload["draft_optical_spec"]["_draft_metadata"]["review_only"] is True


def test_requirement_review_api_preserves_unmapped_and_conflict_records():
    client = TestClient(app)
    intake = _intake_payload(client)
    response = client.post(
        "/api/requirements/review",
        json={
            "intake_result": intake,
            "answers": [
                {
                    "question_id": "q1",
                    "field_name": "wavelength",
                    "value": 1310,
                    "unit": "nm",
                    "status": "user_confirmed",
                },
                {
                    "question_id": "q2",
                    "field_name": "private_review_note",
                    "value": "Keep local preview only.",
                    "status": "user_provided",
                },
            ],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["conflicts"]
    assert payload["unmapped_answers"]
    assert payload["draft_optical_spec"]["simulation"]["source_setting"]["status"] == "ambiguous"
    assert "private_review_note" not in payload["draft_optical_spec"]


def test_requirement_review_fixture_contains_incomplete_warning_evidence():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fixture = json.loads((root / "examples" / "api" / "requirement_review_response.json").read_text())
    assert fixture["draft_status"] == "needs_review"
    assert fixture["validation_preview"]["warnings"]
    assert fixture["validation_preview"]["missing_fields"]
    assert fixture["external_solver_executed"] is False
    assert fixture["upload_performed"] is False
    assert fixture["tag_or_release_action_performed"] is False
