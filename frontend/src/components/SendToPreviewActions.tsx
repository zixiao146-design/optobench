import { useState } from "react";
import { useI18n } from "../i18n/useI18n";

interface SendToPreviewActionsProps {
  disabled?: boolean;
  previewDisabled?: boolean;
  onValidate: () => Promise<void>;
  onAdapterPreview: (tool: string) => Promise<void>;
  onWorkflowPlan: () => Promise<void>;
}

export function SendToPreviewActions({
  disabled = false,
  previewDisabled = false,
  onValidate,
  onAdapterPreview,
  onWorkflowPlan,
}: SendToPreviewActionsProps) {
  const { t } = useI18n();
  const [tool, setTool] = useState("meep");
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.previewBoundary")}</p>
      <div className="button-row compact-left">
        <button type="button" disabled={disabled} onClick={() => void onValidate()}>
          {t("intake.review.sendValidate")}
        </button>
        <button type="button" className="secondary-button" disabled={disabled || previewDisabled} onClick={() => void onWorkflowPlan()}>
          {t("intake.review.sendWorkflow")}
        </button>
      </div>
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
      {previewDisabled ? <p className="inline-boundary">{t("intake.review.incompletePreviewGuard")}</p> : null}
      <button type="button" disabled={disabled || previewDisabled} onClick={() => void onAdapterPreview(tool)}>
        {t("intake.review.sendAdapter")}
      </button>
    </div>
  );
}
