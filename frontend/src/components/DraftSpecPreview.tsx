import { useI18n } from "../i18n/useI18n";

interface DraftSpecPreviewProps {
  fields?: Record<string, unknown>;
  llmSuggestions?: unknown[];
}

export function DraftSpecPreview({ fields, llmSuggestions = [] }: DraftSpecPreviewProps) {
  const { t } = useI18n();
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.draft.boundary")}</p>
      <pre>{JSON.stringify(fields || { draft_status: "proposed" }, null, 2)}</pre>
      {llmSuggestions.length ? (
        <div>
          <strong>{t("intake.draft.llmSuggestions")}</strong>
          <p className="inline-boundary">{t("intake.draft.llmBoundary")}</p>
          <pre>{JSON.stringify(llmSuggestions, null, 2)}</pre>
        </div>
      ) : null}
    </div>
  );
}
