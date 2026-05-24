#!/usr/bin/env python3
"""Check the manual-only Qwen/DashScope live smoke gate."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
GATE_PATH = ROOT / "validation" / "llm" / "qwen_live_smoke_gate.json"
REQUIRED_APPROVAL_PHRASE = (
    "I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake."
)
DEFAULT_PATHS_THAT_MUST_NOT_RUN_LIVE_SMOKE = [
    ROOT / ".github" / "workflows",
    ROOT / "scripts" / "run_rc9_v1_readiness_suite.sh",
    ROOT / "scripts" / "run_quality_gates.sh",
    ROOT / "examples" / "api" / "frontend_fixture_manifest.json",
]
SECRET_PATTERNS = [
    re.compile(r"DASHSCOPE_API_KEY\s*=\s*sk-", re.IGNORECASE),
    re.compile(r"OPENAI_API_KEY\s*=\s*sk-", re.IGNORECASE),
    re.compile(r"api_key\s*=\s*sk-", re.IGNORECASE),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    gate = _load_json(GATE_PATH, errors)
    if gate:
        _check_gate(gate, errors)
    _check_docs_and_scripts(errors)
    _check_no_secret_looking_values(errors)
    _check_default_paths_do_not_run_live_smoke(errors)

    report = {
        "schema_version": "qwen_live_smoke_gate_check.v0.1",
        "status": "passed" if not errors else "failed",
        "checked_gate": str(GATE_PATH.relative_to(ROOT)),
        "gate_status": gate.get("gate_status") if gate else None,
        "live_smoke_approved": gate.get("gate_status") == "approved" if gate else False,
        "codex_automation_must_not_run_live_smoke": True,
        "default_external_llm_called": False,
        "no_network_call_by_default": True,
        "warnings": warnings,
        "errors": errors,
    }
    if args.json_output:
        print(json.dumps(report, indent=2, sort_keys=True))
    elif errors:
        for error in errors:
            print(f"QWEN LIVE SMOKE GATE CHECK FAILED: {error}", file=sys.stderr)
    else:
        print("QWEN LIVE SMOKE GATE CHECK PASSED")
        print("LIVE SMOKE STATUS: not approved")
        print("NO DEFAULT EXTERNAL LLM CALL")
    return 1 if errors else 0


def _load_json(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.exists():
        errors.append(f"missing gate file: {path.relative_to(ROOT)}")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"invalid JSON in {path.relative_to(ROOT)}: {exc}")
        return {}


def _check_gate(gate: dict[str, Any], errors: list[str]) -> None:
    expected = {
        "schema_version": "qwen_live_smoke_gate.v0.1",
        "package_version": "0.9.0rc9",
        "provider": "qwen_dashscope",
        "profile": "openai_compatible",
        "gate_status": "not_approved",
        "execution_mode": "manual_only",
        "required_approval_phrase": REQUIRED_APPROVAL_PHRASE,
    }
    for key, value in expected.items():
        if gate.get(key) != value:
            errors.append(f"{key} must be {value!r}")
    boundaries = gate.get("safety_boundaries", {})
    required_false = {"default_external_llm_called"}
    for key, value in boundaries.items():
        if key in required_false:
            if value is not False:
                errors.append(f"safety boundary {key} must be false")
        elif value is not True:
            errors.append(f"safety boundary {key} must be true")
    evidence = gate.get("evidence_files", {})
    for label, rel_path in evidence.items():
        if not (ROOT / rel_path).exists():
            errors.append(f"evidence file for {label} is missing: {rel_path}")


def _check_docs_and_scripts(errors: list[str]) -> None:
    required_files = [
        "docs/qwen_live_smoke_gate.md",
        "docs/qwen_live_smoke_manual_packet.md",
        "docs/qwen_live_smoke_verification_template.md",
        "scripts/run_qwen_live_smoke.py",
    ]
    for rel_path in required_files:
        path = ROOT / rel_path
        if not path.exists():
            errors.append(f"missing required file: {rel_path}")
            continue
        text = path.read_text(encoding="utf-8")
        if REQUIRED_APPROVAL_PHRASE not in text and rel_path != "docs/qwen_live_smoke_verification_template.md":
            errors.append(f"{rel_path} does not contain required approval phrase")
    gate_doc = (ROOT / "docs/qwen_live_smoke_gate.md").read_text(encoding="utf-8")
    required_phrases = [
        "Qwen live smoke is not approved by default",
        "Codex / automation must not run the live smoke",
        "CI must not run the live smoke",
        "readiness suite must not call Qwen/DashScope",
        "API key must never be committed, printed, logged, returned, or stored",
        "not optical correctness evidence",
    ]
    for phrase in required_phrases:
        if phrase not in gate_doc:
            errors.append(f"gate doc missing phrase: {phrase}")


def _check_no_secret_looking_values(errors: list[str]) -> None:
    paths = [
        ROOT / "validation/llm/qwen_live_smoke_gate.json",
        ROOT / "docs/qwen_live_smoke_gate.md",
        ROOT / "docs/qwen_live_smoke_manual_packet.md",
        ROOT / "docs/qwen_live_smoke_verification_template.md",
        ROOT / "scripts/run_qwen_live_smoke.py",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"secret-looking value found in {path.relative_to(ROOT)}")


def _check_default_paths_do_not_run_live_smoke(errors: list[str]) -> None:
    for path in DEFAULT_PATHS_THAT_MUST_NOT_RUN_LIVE_SMOKE:
        if path.is_dir():
            candidates = sorted(path.glob("*.yml")) + sorted(path.glob("*.yaml"))
        else:
            candidates = [path]
        for candidate in candidates:
            if not candidate.exists():
                continue
            text = candidate.read_text(encoding="utf-8")
            if "run_qwen_live_smoke.py" in text:
                errors.append(f"default path references live smoke script: {candidate.relative_to(ROOT)}")


if __name__ == "__main__":
    raise SystemExit(main())
