import type { RequirementReviewResponse } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { DraftSpecJsonPreview } from "./DraftSpecJsonPreview";
import { HandoffReadinessSummary } from "./HandoffReadinessSummary";
import { ProvenanceSummary } from "./ProvenanceSummary";
import { ReviewConflictsPanel } from "./ReviewConflictsPanel";
import { ReviewSafetyFlags } from "./ReviewSafetyFlags";

interface DraftSpecReviewPanelProps {
  response?: RequirementReviewResponse;
}

export function DraftSpecReviewPanel({ response }: DraftSpecReviewPanelProps) {
  const { t } = useI18n();
  if (!response) {
    return <p className="muted">{t("intake.review.empty")}</p>;
  }
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.boundary")}</p>
      <div className="status-grid compact-grid">
        <div>
          <span>{t("intake.review.draftId")}</span>
          <strong>{response.draft_id}</strong>
        </div>
        <div>
          <span>{t("intake.review.draftStatus")}</span>
          <strong>{response.draft_status}</strong>
        </div>
        <div>
          <span>{t("intake.review.validationStatus")}</span>
          <strong>{String(response.validation_preview?.status || "needs_review")}</strong>
        </div>
      </div>
      <ReviewSafetyFlags flags={response.review.safety_flags} />
      <ReviewConflictsPanel conflicts={response.conflicts} unmappedAnswers={response.unmapped_answers} />
      <HandoffReadinessSummary readiness={response.handoff_readiness || response.review.handoff_readiness} />
      <details>
        <summary className="panel-heading">
          <h3>{t("intake.review.validationPreview")}</h3>
        </summary>
        <pre>{JSON.stringify(response.validation_preview, null, 2)}</pre>
      </details>
      <details>
        <summary className="panel-heading">
          <h3>{t("intake.review.mergedConstraints")}</h3>
        </summary>
        <pre>{JSON.stringify(response.review.merged_constraints, null, 2)}</pre>
      </details>
      <details>
        <summary className="panel-heading">
          <h3>{t("intake.review.unanswered")}</h3>
        </summary>
        <pre>{JSON.stringify(response.review.unanswered_questions, null, 2)}</pre>
      </details>
      <ProvenanceSummary summary={response.review.provenance_summary} />
      <DraftSpecJsonPreview draftSpec={response.draft_optical_spec} />
    </div>
  );
}
