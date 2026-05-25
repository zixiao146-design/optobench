from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend" / "src"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _frontend_source() -> str:
    return "\n".join(
        _read(path)
        for path in FRONTEND.rglob("*")
        if path.suffix in {".ts", ".tsx"}
    )


def test_requirement_intake_frontend_files_exist():
    for path in [
        FRONTEND / "pages" / "RequirementIntakePage.tsx",
        FRONTEND / "components" / "RequirementIntakePanel.tsx",
        FRONTEND / "components" / "ConstraintTable.tsx",
        FRONTEND / "components" / "MissingInputQuestions.tsx",
        FRONTEND / "components" / "MaterialReferenceList.tsx",
        FRONTEND / "components" / "RagContextList.tsx",
        FRONTEND / "components" / "IntakeSafetyFlags.tsx",
        FRONTEND / "components" / "DraftSpecPreview.tsx",
        FRONTEND / "components" / "LlmAuditPanel.tsx",
        FRONTEND / "components" / "LlmConflictPanel.tsx",
        FRONTEND / "components" / "UserMaterialLibraryPanel.tsx",
        FRONTEND / "components" / "UserMaterialInput.tsx",
        FRONTEND / "components" / "UserMaterialValidationResult.tsx",
        FRONTEND / "components" / "MaterialMergeConflictList.tsx",
        FRONTEND / "components" / "RagSearchPanel.tsx",
        FRONTEND / "components" / "RagSearchResults.tsx",
        FRONTEND / "components" / "LlmProviderStatusPanel.tsx",
        FRONTEND / "components" / "MissingQuestionAnswerForm.tsx",
        FRONTEND / "components" / "DraftSpecReviewPanel.tsx",
        FRONTEND / "components" / "DraftSpecJsonPreview.tsx",
        FRONTEND / "components" / "ProvenanceSummary.tsx",
        FRONTEND / "components" / "ReviewConflictsPanel.tsx",
        FRONTEND / "components" / "ReviewSafetyFlags.tsx",
        FRONTEND / "components" / "SendToPreviewActions.tsx",
        FRONTEND / "components" / "HandoffReadinessSummary.tsx",
    ]:
        assert path.exists()


def test_requirement_intake_page_registered_and_localized():
    app = _read(FRONTEND / "App.tsx")
    en = _read(FRONTEND / "i18n" / "en.ts")
    zh = _read(FRONTEND / "i18n" / "zhCN.ts")
    source = _frontend_source()

    assert '"Requirement Intake"' in app
    assert "RequirementIntakePage" in app
    assert '"nav.requirementIntake": "Requirement Intake"' in en
    assert '"nav.requirementIntake": "需求输入"' in zh
    assert "Local RAG grounding is retrieval evidence, not a correctness proof." in source
    assert "用户材料记录是预览/设计辅助数据，必须由用户自行验证。" in source
    assert "External LLM is opt-in and disabled unless explicitly enabled by environment gates." in source
    assert "Redacted prompt preview" in source
    assert "LLM Prompt Audit" in source
    assert "Reviewable draft OpticalSpec export" in source
    assert "Apply answers to draft spec" in source
    assert "Copy draft JSON" in source
    assert "Handoff readiness summary" in source
    assert "Validate Preview readiness" in source
    assert "Adapter Preview readiness" in source
    assert "Workflow Plan readiness" in source
    assert "Not applicable" in source
    assert "交接就绪状态" in source
    assert "不适用" in source


def test_requirement_intake_api_client_methods_are_local_api_only():
    client = _read(FRONTEND / "api" / "client.ts")
    for path in [
        '"/api/requirements/intake"',
        '"/api/requirements/review"',
        '"/api/materials/user-library/validate"',
        '"/api/materials/user-library/merge"',
        '"/api/rag/search"',
        '"/api/llm/providers"',
    ]:
        assert path in client
    forbidden = [
        "api.github.com",
        "gh release",
        "twine",
        "/upload",
        "/publish",
        "/release",
        "/tag",
        "/solver-run",
    ]
    lowered = client.lower()
    for phrase in forbidden:
        assert phrase not in lowered


def test_requirement_intake_demo_fixtures_keep_safety_boundaries():
    demo = _read(FRONTEND / "fixtures" / "demoData.ts")
    for phrase in [
        "demoRequirementIntakeResponse",
        "demoRequirementReviewResponse",
        "demoUserMaterialValidateResponse",
        "demoUserMaterialMergeResponse",
        "demoRagSearchResponse",
        "demoLlmProvidersResponse",
        "redacted_prompt_preview",
        "llm_call_audit",
        "external_llm_called: false",
        "external_solver_executed: false",
        "upload_performed: false",
        "user_must_verify: true",
        "api_key_returned: false",
        "DASHSCOPE_API_KEY",
        "new_external_llm_call_performed: false",
        "tag_or_release_action_performed: false",
        "demoHandoffReadiness",
        "source_of_truth: \"backend:requirements.review_service\"",
        "status: \"blocked\"",
        "status: \"warn\"",
        "status: \"ok\"",
        "not_applicable",
        "status_examples",
        "workflow_plan_input_source: \"draft_review_result\"",
    ]:
        assert phrase in demo
    assert "sk-" not in demo
    assert "api_key:" not in demo


def test_requirement_intake_frontend_has_no_dangerous_controls():
    source = _frontend_source()
    forbidden = [
        "twine upload",
        "gh release create",
        "gh release edit",
        "git tag",
        "Upload to PyPI",
        "Upload to TestPyPI",
        "Create tag",
        "Create release",
        "Run solver",
        "Execute solver",
        "Run Qwen live smoke",
        "DASHSCOPE API key",
        "API key input",
    ]
    for phrase in forbidden:
        assert phrase not in source
    assert "Use external LLM" in source
    assert "Include user material details in LLM prompt" in source
    assert "External LLM opt-in confirmation" in source
    assert "external_llm_called" in source
    assert "LLM output is proposed only and is not confirmed." in source
    assert "Deterministic constraints are not overwritten by LLM suggestions." in source
    assert "Confirmed deterministic fields are not overwritten" in source
    assert "Copy draft JSON" in source
    assert "Download draft JSON" in source
    assert "Send to Validate Preview" in source
    assert "handoff_readiness" in source
    assert "is_complete === false" not in source
    assert "missing_fields.length" not in source
