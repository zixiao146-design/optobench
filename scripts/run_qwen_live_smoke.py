#!/usr/bin/env python3
"""Manual-only Qwen/DashScope live smoke runner.

Default and dry-run paths do not perform network calls. A live call is possible
only for a future maintainer manual run with the exact approval phrase and all
environment gates present.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from optical_spec_agent.llm.audit import LLMCallAuditRecord  # noqa: E402
from optical_spec_agent.llm.prompting import (  # noqa: E402
    LLMPromptContext,
    PROMPT_POLICY_VERSION,
    build_requirement_intake_prompt_bundle,
)
from optical_spec_agent.llm.providers import (  # noqa: E402
    ExternalLLMConfig,
    ExternalLLMResult,
    OpenAICompatibleProvider,
)
from optical_spec_agent.llm.redaction import redacted_preview, redact_secrets  # noqa: E402
from optical_spec_agent.requirements import RequirementIntakeRequest, run_requirement_intake  # noqa: E402


REQUIRED_APPROVAL_PHRASE = (
    "I approve running the Qwen/DashScope live smoke for optical-spec-agent requirement intake."
)
OPTIONAL_SOLVER_ENV_VARS = (
    "OSA_RUN_OPTIONAL_GMSH_VALIDATION",
    "OSA_RUN_OPTIONAL_MEEP_VALIDATION",
    "OSA_RUN_OPTIONAL_MPB_VALIDATION",
    "OSA_RUN_OPTIONAL_OPTILAND_VALIDATION",
    "OSA_RUN_OPTIONAL_ELMER_VALIDATION",
)
DEFAULT_TEXT = (
    "Design a Si waveguide at 1550 nm with SiO2 cladding. "
    "Ask missing simulation questions."
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", default=DEFAULT_TEXT)
    parser.add_argument("--approval-phrase", default="")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--json", action="store_true", dest="json_output")
    parser.add_argument("--output")
    parser.add_argument("--markdown-output")
    parser.add_argument("--include-user-material-details-for-llm", action="store_true")
    args = parser.parse_args()

    optional_blockers = _optional_solver_blockers()
    if optional_blockers:
        report = _blocked_report(
            args=args,
            blocked_reason="optional_solver_opt_in_set",
            warnings=[f"{name} is set; live LLM smoke refuses solver opt-in environments." for name in optional_blockers],
        )
        _emit(report, json_output=args.json_output)
        return 2

    prompt_bundle = _build_prompt_bundle(
        text=args.text,
        include_user_material_details=args.include_user_material_details_for_llm,
    )

    if args.dry_run:
        report = _base_report(
            args=args,
            status="dry_run",
            called=False,
            network_call_performed=False,
            warnings=["Dry run only; no Qwen/DashScope network call was performed."],
            prompt_bundle=prompt_bundle,
            llm_result=None,
        )
        _write_outputs_if_requested(args, report)
        _emit(report, json_output=args.json_output)
        return 0

    if args.mock:
        llm_result = ExternalLLMResult(
            provider="mock_openai_compatible",
            model="mock-qwen-compatible-preview",
            called=True,
            content=(
                "Proposed suggestion: keep the deterministic 1550 nm Si waveguide "
                "constraints and ask for geometry, boundary condition, mesh, and "
                "simulation domain details before any solver work. This is not confirmed."
            ),
            usage={"mock_prompt_chars": len(prompt_bundle.redacted_user_prompt)},
            warnings=["Mock provider only; no Qwen/DashScope network call was performed."],
            redacted_prompt_preview=prompt_bundle.redacted_prompt_preview,
            network_call_performed=False,
            output_status="mocked",
        )
        report = _base_report(
            args=args,
            status="mock",
            called=True,
            network_call_performed=False,
            warnings=[*prompt_bundle.warnings, *llm_result.warnings],
            prompt_bundle=prompt_bundle,
            llm_result=llm_result,
        )
        _write_outputs_if_requested(args, report)
        _emit(report, json_output=args.json_output)
        return 0

    env_warnings = _live_env_warnings(args.approval_phrase)
    if env_warnings:
        report = _base_report(
            args=args,
            status="blocked",
            called=False,
            network_call_performed=False,
            warnings=env_warnings,
            prompt_bundle=prompt_bundle,
            llm_result=None,
        )
        report["blocked_reason"] = _blocked_reason_from_warnings(env_warnings)
        _emit(report, json_output=args.json_output)
        return 2

    if not args.output or not args.markdown_output:
        report = _base_report(
            args=args,
            status="blocked",
            called=False,
            network_call_performed=False,
            warnings=["Live smoke requires both --output and --markdown-output for redacted evidence."],
            prompt_bundle=prompt_bundle,
            llm_result=None,
        )
        report["blocked_reason"] = "evidence_output_required"
        _emit(report, json_output=args.json_output)
        return 2

    config = ExternalLLMConfig(
        provider="qwen_dashscope",
        model=os.environ["OSA_LLM_MODEL"],
        base_url=os.environ["OSA_LLM_BASE_URL"],
        api_key_env=os.environ["OSA_LLM_API_KEY_ENV"],
        enabled=True,
    )
    provider = OpenAICompatibleProvider(config, transport=_openai_compatible_transport)
    llm_result = provider.generate(
        f"{prompt_bundle.system_prompt}\n\n{prompt_bundle.redacted_user_prompt}"
    )
    report = _base_report(
        args=args,
        status="passed" if llm_result.called else "failed",
        called=llm_result.called,
        network_call_performed=llm_result.network_call_performed,
        warnings=[*prompt_bundle.warnings, *llm_result.warnings],
        prompt_bundle=prompt_bundle,
        llm_result=llm_result,
    )
    if not llm_result.called:
        report["blocked_reason"] = "provider_error_or_no_response"
        _emit(report, json_output=args.json_output)
        return 1

    _write_json(Path(args.output), report)
    _write_markdown(Path(args.markdown_output), report)
    _emit(report, json_output=args.json_output)
    return 0


def _build_prompt_bundle(*, text: str, include_user_material_details: bool):
    intake = run_requirement_intake(
        RequirementIntakeRequest(
            text=text,
            use_external_llm=False,
            use_rag=True,
            include_user_material_details_for_llm=False,
        )
    )
    return build_requirement_intake_prompt_bundle(
        LLMPromptContext(
            original_text=intake.original_text,
            detected_language=intake.detected_language,
            deterministic_constraints=[item.model_dump(mode="json") for item in intake.extracted_constraints],
            material_references=[item.model_dump(mode="json") for item in intake.material_references],
            retrieved_context=intake.retrieved_context,
            missing_inputs=intake.missing_inputs,
            recommended_questions=intake.recommended_questions,
            safety_flags={
                "external_solver_executed": False,
                "upload_performed": False,
                "tag_or_release_action_performed": False,
                "production_grade_validation_claimed": False,
                "formal_convergence_proof_claimed": False,
                "optical_correctness_claimed": False,
            },
            include_user_material_details=include_user_material_details,
            user_material_details=[],
        )
    )


def _base_report(
    *,
    args: argparse.Namespace,
    status: str,
    called: bool,
    network_call_performed: bool,
    warnings: list[str],
    prompt_bundle: Any,
    llm_result: ExternalLLMResult | None,
) -> dict[str, Any]:
    api_key_env = os.getenv("OSA_LLM_API_KEY_ENV", "DASHSCOPE_API_KEY")
    provider = llm_result.provider if llm_result else "qwen_dashscope"
    model = llm_result.model if llm_result and llm_result.model else os.getenv("OSA_LLM_MODEL")
    output_status = llm_result.output_status if llm_result else "not_called"
    audit = LLMCallAuditRecord(
        provider=provider,
        model=model,
        enabled_requested=not args.dry_run,
        environment_gate_enabled=os.getenv("OSA_ENABLE_EXTERNAL_LLM") == "1",
        api_key_env_present=bool(os.getenv(api_key_env)),
        called=called,
        blocked_reason=None if called else ("dry_run" if args.dry_run else "manual_gate_not_satisfied"),
        prompt_policy_version=prompt_bundle.prompt_policy_version,
        redacted_prompt_preview=prompt_bundle.redacted_prompt_preview,
        retrieved_context_sources=prompt_bundle.included_context_sources,
        user_material_details_included=args.include_user_material_details_for_llm,
        warnings=warnings,
        output_status=output_status,
        network_call_performed=network_call_performed,
    )
    content = llm_result.content if llm_result and llm_result.content else None
    llm_suggestions = []
    if content:
        llm_suggestions.append(
            {
                "source": provider,
                "status": "proposed",
                "confirmed": False,
                "content": redact_secrets(content),
            }
        )
    return {
        "schema_version": "qwen_live_smoke_result.v0.1",
        "status": status,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "provider": provider,
        "profile": "openai_compatible",
        "model": model,
        "called": called,
        "network_call_performed": network_call_performed,
        "prompt_policy_version": PROMPT_POLICY_VERSION,
        "redacted_prompt_preview": prompt_bundle.redacted_prompt_preview,
        "llm_call_audit": audit.model_dump(mode="json"),
        "warnings": [redact_secrets(item) for item in warnings],
        "response_preview": redacted_preview(content) if content else None,
        "llm_suggestions": llm_suggestions,
        "usage": llm_result.usage if llm_result else None,
        "safety_flags": {
            "external_solver_executed": False,
            "upload_performed": False,
            "tag_or_release_action_performed": False,
            "production_grade_validation_claimed": False,
            "formal_convergence_proof_claimed": False,
            "optical_correctness_claimed": False,
            "api_key_value_recorded": False,
            "user_material_details_included": args.include_user_material_details_for_llm,
        },
        "result_scope": (
            "Provider connectivity and response-format smoke only; not physical validation, "
            "not solver validation, not formal convergence proof, and not optical correctness evidence."
        ),
    }


def _blocked_report(*, args: argparse.Namespace, blocked_reason: str, warnings: list[str]) -> dict[str, Any]:
    prompt_bundle = _build_prompt_bundle(
        text=args.text,
        include_user_material_details=args.include_user_material_details_for_llm,
    )
    report = _base_report(
        args=args,
        status="blocked",
        called=False,
        network_call_performed=False,
        warnings=warnings,
        prompt_bundle=prompt_bundle,
        llm_result=None,
    )
    report["blocked_reason"] = blocked_reason
    return report


def _live_env_warnings(approval_phrase: str) -> list[str]:
    warnings: list[str] = []
    if approval_phrase != REQUIRED_APPROVAL_PHRASE:
        warnings.append("Exact Qwen/DashScope live smoke approval phrase was not provided.")
    expected = {
        "OSA_ENABLE_EXTERNAL_LLM": "1",
        "OSA_LLM_PROVIDER": "qwen_dashscope",
        "OSA_LLM_API_KEY_ENV": "DASHSCOPE_API_KEY",
    }
    for name, value in expected.items():
        if os.getenv(name) != value:
            warnings.append(f"{name} must be set to {value}.")
    for name in ("OSA_LLM_MODEL", "OSA_LLM_BASE_URL"):
        if not os.getenv(name):
            warnings.append(f"{name} must be set.")
    api_key_env = os.getenv("OSA_LLM_API_KEY_ENV", "DASHSCOPE_API_KEY")
    if not os.getenv(api_key_env):
        warnings.append(f"{api_key_env} must be set in the environment.")
    return warnings


def _blocked_reason_from_warnings(warnings: list[str]) -> str:
    joined = " ".join(warnings)
    if "approval phrase" in joined:
        return "approval_phrase_missing_or_mismatched"
    if "DASHSCOPE_API_KEY" in joined:
        return "api_key_env_missing"
    return "environment_gate_missing"


def _optional_solver_blockers() -> list[str]:
    return [
        name
        for name in OPTIONAL_SOLVER_ENV_VARS
        if os.getenv(name) not in {None, "", "0"}
    ]


def _openai_compatible_transport(prompt: str, config: ExternalLLMConfig) -> dict[str, Any]:
    if not config.base_url or not config.model or not config.api_key_env:
        raise RuntimeError("provider configuration is incomplete")
    api_key = os.getenv(config.api_key_env)
    if not api_key:
        raise RuntimeError(f"{config.api_key_env} is not set")
    endpoint = _chat_completions_endpoint(config.base_url)
    payload = {
        "model": config.model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": config.max_tokens,
        "temperature": 0,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=config.timeout_s) as response:  # noqa: S310
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {redacted_preview(body)}") from exc
    choices = data.get("choices") or []
    content = None
    if choices:
        content = (choices[0].get("message") or {}).get("content")
    return {
        "content": content,
        "usage": data.get("usage"),
        "warnings": [],
    }


def _chat_completions_endpoint(base_url: str) -> str:
    cleaned = base_url.rstrip("/")
    if cleaned.endswith("/chat/completions"):
        return cleaned
    return f"{cleaned}/chat/completions"


def _write_json(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_outputs_if_requested(args: argparse.Namespace, report: dict[str, Any]) -> None:
    if args.output:
        _write_json(Path(args.output), report)
    if args.markdown_output:
        _write_markdown(Path(args.markdown_output), report)


def _write_markdown(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    suggestion_lines: list[str] = []
    for item in report.get("llm_suggestions", []):
        suggestion_lines.extend(
            [
                f"- Source: {item.get('source')}",
                f"  Status: {item.get('status')} / not confirmed",
                f"  Content: {item.get('content')}",
            ]
        )
    if not suggestion_lines:
        suggestion_lines.append("- None.")
    text = "\n".join(
        [
            "# Qwen / DashScope Live Smoke Verification",
            "",
            f"- Status: {report['status']}",
            f"- Provider: {report['provider']}",
            f"- Model: {report.get('model')}",
            f"- Called: {report['called']}",
            f"- Network call performed: {report['network_call_performed']}",
            f"- Prompt policy: {report['prompt_policy_version']}",
            f"- Result scope: {report['result_scope']}",
            "",
            "## Redacted Prompt Preview",
            "",
            report["redacted_prompt_preview"] or "",
            "",
            "## LLM Suggestions",
            "",
            *suggestion_lines,
            "",
            "## Safety Markers",
            "",
            "- NO SOLVER EXECUTION PERFORMED",
            "- NO UPLOAD PERFORMED",
            "- NO TAG OR RELEASE ACTION PERFORMED",
            "- NO API KEY VALUE RECORDED",
            "- No production-grade physical validation claim is made.",
            "- No formal convergence proof claim is made.",
            "- No optical correctness claim is made.",
            "",
        ]
    )
    path.write_text(text, encoding="utf-8")


def _emit(report: dict[str, Any], *, json_output: bool) -> None:
    if json_output:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"Qwen live smoke status: {report['status']}")
        print(f"Called: {report['called']}")
        print(f"Network call performed: {report['network_call_performed']}")
        for warning in report.get("warnings", []):
            print(f"WARNING: {warning}")


if __name__ == "__main__":
    raise SystemExit(main())
