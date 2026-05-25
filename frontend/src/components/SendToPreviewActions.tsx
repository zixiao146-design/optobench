import { useState } from "react";
import type { HandoffReadiness, HandoffReadinessPath } from "../api/types";
import { useI18n } from "../i18n/useI18n";

interface SendToPreviewActionsProps {
  disabled?: boolean;
  readiness?: HandoffReadiness;
  onValidate: () => Promise<void>;
  onAdapterPreview: (tool: string) => Promise<void>;
  onWorkflowPlan: () => Promise<void>;
}

export function SendToPreviewActions({
  disabled = false,
  readiness,
  onValidate,
  onAdapterPreview,
  onWorkflowPlan,
}: SendToPreviewActionsProps) {
  const { t } = useI18n();
  const [tool, setTool] = useState("meep");
  const validateReadiness = readiness?.validate_preview;
  const adapterReadiness = readiness?.adapter_preview;
  const workflowReadiness = readiness?.workflow_plan;
  const validateDisabled = disabled || !isManualPreviewAvailable(validateReadiness);
  const adapterDisabled = disabled || !isManualPreviewAvailable(adapterReadiness);
  const workflowDisabled = disabled || !isManualPreviewAvailable(workflowReadiness);
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.previewBoundary")}</p>
      <div className="button-row compact-left">
        <button type="button" disabled={validateDisabled} onClick={() => void onValidate()}>
          {t("intake.review.sendValidate")}
        </button>
        <button type="button" className="secondary-button" disabled={workflowDisabled} onClick={() => void onWorkflowPlan()}>
          {t("intake.review.sendWorkflow")}
        </button>
      </div>
      <PreviewButtonGuard label={t("intake.review.sendValidate")} path={validateReadiness} />
      <PreviewButtonGuard label={t("intake.review.sendWorkflow")} path={workflowReadiness} />
      <label>
        {t("intake.review.adapterTool")}
        <select value={tool} onChange={(event) => setTool(event.target.value)}>
          <option value="meep">meep</option>
          <option value="mpb">mpb</option>
          <option value="gmsh">gmsh</option>
          <option value="elmer">elmer</option>
          <option value="optiland">optiland</option>
        </select>
      </label>
      <PreviewButtonGuard label={t("intake.review.sendAdapter")} path={adapterReadiness} />
      <button type="button" disabled={adapterDisabled} onClick={() => void onAdapterPreview(tool)}>
        {t("intake.review.sendAdapter")}
      </button>
    </div>
  );
}

function isManualPreviewAvailable(path?: HandoffReadinessPath) {
  return path?.status === "ok" || path?.status === "warn";
}

function PreviewButtonGuard({ label, path }: { label: string; path?: HandoffReadinessPath }) {
  const { t } = useI18n();
  if (!path) {
    return <p className="inline-boundary">{`${label}: ${t("intake.handoff.noReadiness")}`}</p>;
  }
  if (path.status === "ok" || path.status === "warn") {
    return path.warnings?.length ? <p className="inline-boundary">{`${label}: ${path.warnings[0]}`}</p> : null;
  }
  const reason = path.blockers?.[0] || path.recommended_next_actions?.[0] || t(`intake.handoff.status.${path.status}`);
  const nextAction = path.recommended_next_actions?.[0];
  return (
    <p className="inline-boundary">
      {`${label}: ${t("intake.handoff.disabledReason")} ${reason}`}
      {nextAction ? ` ${t("intake.handoff.nextAction")} ${nextAction}` : ""}
    </p>
  );
}
