from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake


ROOT = Path(__file__).resolve().parents[1]


def test_requirement_review_cli_writes_review_only_draft_json(tmp_path: Path):
    intake = run_requirement_intake(
        RequirementIntakeRequest(
            text="Design a Si waveguide at 1550 nm with SiO2 cladding.",
            use_external_llm=False,
        )
    )
    intake_file = tmp_path / "intake.json"
    answers_file = tmp_path / "answers.json"
    output_file = tmp_path / "draft_spec.json"
    intake_file.write_text(intake.model_dump_json(indent=2), encoding="utf-8")
    answers_file.write_text(
        json.dumps(
            [
                {
                    "question_id": "missing:geometry_or_dimensions",
                    "field_name": "geometry_or_dimensions",
                    "value": "core width 500 nm, height 220 nm",
                    "status": "user_provided",
                },
                {
                    "question_id": "freeform",
                    "field_name": "freeform_review_note",
                    "value": "Keep this as a local preview draft.",
                    "status": "user_provided",
                },
            ]
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "optical_spec_agent",
            "requirement-review",
            "--intake-file",
            str(intake_file),
            "--answers-file",
            str(answers_file),
            "--output",
            str(output_file),
            "--json",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["draft_status"] == "needs_review"
    assert payload["unmapped_answers"]
    assert payload["safety_flags"]["external_solver_executed"] is False
    assert payload["safety_flags"]["upload_performed"] is False
    assert payload["safety_flags"]["tag_or_release_action_performed"] is False
    assert payload["safety_flags"]["new_external_llm_call_performed"] is False
    assert output_file.exists()
    draft = json.loads(output_file.read_text(encoding="utf-8"))
    assert draft["_draft_metadata"]["review_only"] is True
    assert draft["_draft_metadata"]["not_production_ready"] is True
