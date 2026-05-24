import { useState } from "react";
import { useI18n } from "../i18n/useI18n";

interface DraftSpecJsonPreviewProps {
  draftSpec?: Record<string, unknown>;
}

export function DraftSpecJsonPreview({ draftSpec }: DraftSpecJsonPreviewProps) {
  const { t } = useI18n();
  const [message, setMessage] = useState("");
  const payload = JSON.stringify(draftSpec || { draft_status: "needs_review" }, null, 2);

  async function copyJson() {
    try {
      await navigator.clipboard.writeText(payload);
      setMessage(t("intake.review.copyDone"));
    } catch {
      setMessage(t("intake.review.copyFailed"));
    }
  }

  function downloadJson() {
    const blob = new Blob([payload], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "draft-optical-spec.json";
    link.click();
    URL.revokeObjectURL(url);
    setMessage(t("intake.review.downloadStarted"));
  }

  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.jsonBoundary")}</p>
      <div className="button-row compact-left">
        <button type="button" onClick={() => void copyJson()} disabled={!draftSpec}>
          {t("intake.review.copyJson")}
        </button>
        <button type="button" className="secondary-button" onClick={downloadJson} disabled={!draftSpec}>
          {t("intake.review.downloadJson")}
        </button>
      </div>
      {message ? <p className="muted">{message}</p> : null}
      <pre>{payload}</pre>
    </div>
  );
}
