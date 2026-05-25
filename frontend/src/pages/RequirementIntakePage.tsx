import { useEffect, useMemo, useState } from "react";
import { agentApi } from "../api/client";
import { stateFromPayload, type RemoteState } from "../api/state";
import type {
  AdapterPreviewResponse,
  LlmProvidersResponse,
  RagSearchResponse,
  RequirementAnswer,
  RequirementIntakeRequest,
  RequirementIntakeResponse,
  RequirementReviewResponse,
  UserMaterialLibraryMergeResponse,
  UserMaterialLibraryRequest,
  UserMaterialLibraryValidateResponse,
  ValidateResponse,
  WorkflowPlanResponse,
} from "../api/types";
import { ApiDisconnectedNotice } from "../components/ApiDisconnectedNotice";
import { BoundaryBadge } from "../components/BoundaryBadge";
import { ConstraintTable } from "../components/ConstraintTable";
import { DiagnosticsPanel } from "../components/DiagnosticsPanel";
import { DraftSpecPreview } from "../components/DraftSpecPreview";
import { DraftSpecReviewPanel } from "../components/DraftSpecReviewPanel";
import { ErrorState } from "../components/ErrorState";
import { IntakeSafetyFlags } from "../components/IntakeSafetyFlags";
import { JsonPanel } from "../components/JsonPanel";
import { LlmAuditPanel } from "../components/LlmAuditPanel";
import { LlmConflictPanel } from "../components/LlmConflictPanel";
import { LlmProviderStatusPanel } from "../components/LlmProviderStatusPanel";
import { LoadingState } from "../components/LoadingState";
import { MaterialReferenceList } from "../components/MaterialReferenceList";
import { MissingQuestionAnswerForm } from "../components/MissingQuestionAnswerForm";
import { MissingInputQuestions } from "../components/MissingInputQuestions";
import { RagContextList } from "../components/RagContextList";
import { RagSearchPanel } from "../components/RagSearchPanel";
import { RecommendedActions } from "../components/RecommendedActions";
import { RequirementIntakePanel } from "../components/RequirementIntakePanel";
import { SendToPreviewActions } from "../components/SendToPreviewActions";
import { UserMaterialLibraryPanel } from "../components/UserMaterialLibraryPanel";
import {
  demoAdapterPreview,
  demoLlmProvidersResponse,
  demoRagSearchResponse,
  demoRequirementIntakeResponse,
  demoRequirementReviewResponse,
  demoUserMaterialMergeResponse,
  demoUserMaterialValidateResponse,
  demoValidateResponse,
  demoWorkflowPlan,
} from "../fixtures/demoData";
import { useI18n } from "../i18n/useI18n";

const ENGLISH_EXAMPLE =
  "Design a Si waveguide at 1550 nm with SiO2 cladding and suggest missing simulation parameters.";
const CHINESE_EXAMPLE = "设计一个 1550nm 的硅波导，包层 SiO2，如果缺参数请提问。";

export function RequirementIntakePage() {
  const { language, t } = useI18n();
  const [intake, setIntake] = useState<RemoteState<RequirementIntakeResponse>>({ status: "idle" });
  const [materialValidate, setMaterialValidate] = useState<RemoteState<UserMaterialLibraryValidateResponse>>({
    status: "idle",
  });
  const [materialMerge, setMaterialMerge] = useState<RemoteState<UserMaterialLibraryMergeResponse>>({
    status: "idle",
  });
  const [ragSearch, setRagSearch] = useState<RemoteState<RagSearchResponse>>({ status: "idle" });
  const [providers, setProviders] = useState<RemoteState<LlmProvidersResponse>>({ status: "loading" });
  const [review, setReview] = useState<RemoteState<RequirementReviewResponse>>({ status: "idle" });
  const [validatePreview, setValidatePreview] = useState<RemoteState<ValidateResponse>>({ status: "idle" });
  const [adapterPreview, setAdapterPreview] = useState<RemoteState<AdapterPreviewResponse>>({ status: "idle" });
  const [workflowPreview, setWorkflowPreview] = useState<RemoteState<WorkflowPlanResponse>>({ status: "idle" });

  useEffect(() => {
    let active = true;
    void agentApi.listLlmProviders().then((payload) => {
      if (active) {
        setProviders(stateFromPayload(payload, demoLlmProvidersResponse, t("intake.llm.demo")));
      }
    });
    return () => {
      active = false;
    };
  }, [t]);

  const exampleText = language === "zh-CN" ? CHINESE_EXAMPLE : ENGLISH_EXAMPLE;
  const isBusy = [intake.status, materialValidate.status, materialMerge.status, ragSearch.status].includes("loading");
  const intakeResult = intake.data?.intake;
  const draftSpec = review.data?.draft_optical_spec;
  const handoffReadiness = review.data?.handoff_readiness || review.data?.review.handoff_readiness;
  const combinedActions = useMemo(
    () =>
      intake.data?.recommended_next_actions ||
      intake.error?.recommended_next_actions ||
      materialValidate.data?.recommended_next_actions ||
      materialMerge.data?.recommended_next_actions,
    [intake.data, intake.error, materialMerge.data, materialValidate.data],
  );

  async function runIntake(request: RequirementIntakeRequest) {
    setIntake({ status: "loading", message: t("intake.loading") });
    const payload = await agentApi.requirementIntake({
      ...request,
      use_external_llm: request.use_external_llm === true,
      include_user_material_details_for_llm:
        request.use_external_llm === true && request.include_user_material_details_for_llm === true,
    });
    setIntake(stateFromPayload(payload, demoRequirementIntakeResponse, t("intake.demo")));
  }

  async function validateMaterials(request: UserMaterialLibraryRequest) {
    setMaterialValidate({ status: "loading", message: t("intake.materialLibrary.validating") });
    const payload = await agentApi.validateUserMaterialLibrary(request);
    setMaterialValidate(stateFromPayload(payload, demoUserMaterialValidateResponse, t("intake.materialLibrary.demo")));
  }

  async function mergeMaterials(request: UserMaterialLibraryRequest) {
    setMaterialMerge({ status: "loading", message: t("intake.materialLibrary.merging") });
    const payload = await agentApi.mergeUserMaterialLibrary(request);
    setMaterialMerge(stateFromPayload(payload, demoUserMaterialMergeResponse, t("intake.materialLibrary.demo")));
  }

  async function searchRag(request: { query: string; top_k?: number }) {
    setRagSearch({ status: "loading", message: t("intake.ragSearch.searching") });
    const payload = await agentApi.ragSearch(request);
    setRagSearch(stateFromPayload(payload, demoRagSearchResponse, t("intake.ragSearch.demo")));
  }

  async function applyReview(payload: { answers: RequirementAnswer[]; target_adapter?: string | null }) {
    if (!intakeResult) return;
    setReview({ status: "loading", message: t("intake.review.loading") });
    const response = await agentApi.requirementReview({
      intake_result: intakeResult,
      answers: payload.answers,
      target_adapter: payload.target_adapter,
      include_unanswered: true,
    });
    setReview(stateFromPayload(response, demoRequirementReviewResponse, t("intake.review.demo")));
  }

  async function sendValidatePreview() {
    if (!draftSpec || !allowsManualPreview(handoffReadiness?.validate_preview?.status)) return;
    setValidatePreview({ status: "loading", message: t("intake.review.validateLoading") });
    const payload = await agentApi.validateSpec({ spec: draftSpec });
    setValidatePreview(stateFromPayload(payload, demoValidateResponse, t("intake.review.previewDemo")));
  }

  async function sendAdapterPreview(tool: string) {
    if (!draftSpec || !allowsManualPreview(handoffReadiness?.adapter_preview?.status)) return;
    setAdapterPreview({ status: "loading", message: t("intake.review.adapterLoading") });
    const payload = await agentApi.getAdapterPreview({ spec: draftSpec, tool });
    setAdapterPreview(stateFromPayload(payload, demoAdapterPreview, t("intake.review.previewDemo")));
  }

  async function sendWorkflowPlan() {
    if (!draftSpec || !allowsManualPreview(handoffReadiness?.workflow_plan?.status)) return;
    setWorkflowPreview({ status: "loading", message: t("intake.review.workflowLoading") });
    const payload = await agentApi.getWorkflowPlan({ spec: draftSpec, tool: "auto" });
    setWorkflowPreview(stateFromPayload(payload, demoWorkflowPlan, t("intake.review.previewDemo")));
  }

  return (
    <div className="page-grid">
      <section className="page-panel wide command-hero">
        <div className="page-title">
          <span>{t("intake.kicker")}</span>
          <h2>{t("intake.title")}</h2>
          <p>{t("intake.description")}</p>
        </div>
        <div className="boundary-row">
          <BoundaryBadge>{t("intake.badge.local")}</BoundaryBadge>
          <BoundaryBadge>{t("intake.badge.noSolver")}</BoundaryBadge>
          <BoundaryBadge>{t("intake.badge.noLlm")}</BoundaryBadge>
          <BoundaryBadge tone="notice">{t("intake.badge.noRelease")}</BoundaryBadge>
        </div>
      </section>

      <RequirementIntakePanel initialText={exampleText} onSubmit={runIntake} loading={intake.status === "loading"} />

      {intake.status === "loading" ? <LoadingState label={t("intake.loading")} /> : null}
      {intake.status === "demo" ? <ApiDisconnectedNotice message={intake.message} /> : null}
      {intake.status === "error" && intake.error ? (
        <ErrorState message={intake.error.message} actions={intake.error.recommended_next_actions} />
      ) : null}

      <section className="page-panel wide">
        <h3>{t("intake.summary.title")}</h3>
        <div className="status-grid compact-grid">
          <div>
            <span>{t("intake.summary.language")}</span>
            <strong>{intakeResult?.detected_language || "—"}</strong>
          </div>
          <div>
            <span>{t("intake.summary.domains")}</span>
            <strong>{intakeResult?.application_domain_candidates.join(", ") || "—"}</strong>
          </div>
          <div>
            <span>{t("intake.summary.confidence")}</span>
            <strong>{intakeResult?.confidence ?? "—"}</strong>
          </div>
          <div>
            <span>external_llm_called</span>
            <strong>{String(intake.data?.external_llm_called ?? false)}</strong>
          </div>
        </div>
      </section>

      <section className="page-panel wide">
        <h3>{t("intake.constraints.title")}</h3>
        <ConstraintTable constraints={intakeResult?.extracted_constraints || []} />
      </section>

      <section className="page-panel">
        <h3>{t("intake.materialRefs.title")}</h3>
        <MaterialReferenceList references={intakeResult?.material_references || []} />
      </section>

      <section className="page-panel">
        <h3>{t("intake.missing.title")}</h3>
        <MissingInputQuestions
          missingInputs={intakeResult?.missing_inputs || []}
          questions={intakeResult?.recommended_questions || []}
        />
      </section>

      <section className="page-panel wide">
        <h3>{t("intake.review.title")}</h3>
        <MissingQuestionAnswerForm intake={intakeResult} onSubmit={applyReview} loading={review.status === "loading"} />
      </section>

      {review.status === "loading" ? <LoadingState label={t("intake.review.loading")} /> : null}
      {review.status === "demo" ? <ApiDisconnectedNotice message={review.message} /> : null}
      {review.status === "error" && review.error ? (
        <ErrorState message={review.error.message} actions={review.error.recommended_next_actions} />
      ) : null}

      <section className="page-panel wide">
        <h3>{t("intake.review.draftTitle")}</h3>
        <DraftSpecReviewPanel response={review.data} />
      </section>

      <section className="page-panel wide">
        <h3>{t("intake.review.previewActions")}</h3>
        <SendToPreviewActions
          disabled={!draftSpec}
          readiness={handoffReadiness}
          onValidate={sendValidatePreview}
          onAdapterPreview={sendAdapterPreview}
          onWorkflowPlan={sendWorkflowPlan}
        />
      </section>

      <section className="page-panel">
        <h3>{t("intake.rag.title")}</h3>
        <p className="inline-boundary">{t("intake.rag.boundary")}</p>
        <RagContextList contexts={intakeResult?.retrieved_context || []} />
      </section>

      <section className="page-panel">
        <h3>{t("intake.safety.title")}</h3>
        <IntakeSafetyFlags flags={intakeResult?.safety_flags} />
      </section>

      <section className="page-panel wide">
        <h3>{t("intake.draft.title")}</h3>
        <DraftSpecPreview
          fields={intakeResult?.draft_optical_spec_fields}
          llmSuggestions={intakeResult?.llm_suggestions || []}
        />
      </section>

      <LlmAuditPanel
        audit={intakeResult?.llm_call_audit || intake.data?.llm_call_audit}
        redactedPromptPreview={intakeResult?.redacted_prompt_preview || intake.data?.redacted_prompt_preview}
      />

      <LlmConflictPanel conflicts={intakeResult?.conflicts || intake.data?.conflicts || []} />

      <UserMaterialLibraryPanel
        validateResult={materialValidate.data}
        mergeResult={materialMerge.data}
        onValidate={validateMaterials}
        onMerge={mergeMaterials}
        loading={isBusy}
      />

      {materialValidate.status === "demo" ? <ApiDisconnectedNotice message={materialValidate.message} /> : null}
      {materialMerge.status === "demo" ? <ApiDisconnectedNotice message={materialMerge.message} /> : null}
      {materialValidate.status === "error" && materialValidate.error ? (
        <ErrorState message={materialValidate.error.message} actions={materialValidate.error.recommended_next_actions} />
      ) : null}
      {materialMerge.status === "error" && materialMerge.error ? (
        <ErrorState message={materialMerge.error.message} actions={materialMerge.error.recommended_next_actions} />
      ) : null}

      <RagSearchPanel result={ragSearch.data} onSearch={searchRag} loading={ragSearch.status === "loading"} />
      {ragSearch.status === "demo" ? <ApiDisconnectedNotice message={ragSearch.message} /> : null}
      {ragSearch.status === "error" && ragSearch.error ? (
        <ErrorState message={ragSearch.error.message} actions={ragSearch.error.recommended_next_actions} />
      ) : null}

      <LlmProviderStatusPanel providers={providers.data} />
      {providers.status === "demo" ? <ApiDisconnectedNotice message={providers.message} /> : null}
      {providers.status === "error" && providers.error ? (
        <ErrorState message={providers.error.message} actions={providers.error.recommended_next_actions} />
      ) : null}

      <DiagnosticsPanel diagnostics={intake.data?.diagnostics || intake.error?.diagnostics} title={t("intake.diagnostics")} />
      <RecommendedActions actions={combinedActions} title={t("intake.actions")} />
      <JsonPanel title={t("intake.rawJson")} value={intake.data || intake.error || { status: intake.status }} />
      <JsonPanel title={t("intake.review.rawJson")} value={review.data || review.error || { status: review.status }} />
      <JsonPanel title={t("intake.review.validateJson")} value={validatePreview.data || validatePreview.error || { status: validatePreview.status }} />
      <JsonPanel title={t("intake.review.adapterJson")} value={adapterPreview.data || adapterPreview.error || { status: adapterPreview.status }} />
      <JsonPanel title={t("intake.review.workflowJson")} value={workflowPreview.data || workflowPreview.error || { status: workflowPreview.status }} />
      <JsonPanel title={t("intake.materialJson")} value={materialMerge.data || materialValidate.data || { status: materialValidate.status }} />
      <JsonPanel title={t("intake.ragJson")} value={ragSearch.data || { status: ragSearch.status }} />
      <JsonPanel title={t("intake.llmJson")} value={providers.data || providers.error || { status: providers.status }} />
    </div>
  );
}

function allowsManualPreview(status?: string) {
  return status === "ok" || status === "warn";
}
