import { useI18n } from "../i18n/useI18n";

interface ProvenanceSummaryProps {
  summary?: Record<string, unknown>;
}

export function ProvenanceSummary({ summary }: ProvenanceSummaryProps) {
  const { t } = useI18n();
  if (!summary) return <p className="muted">{t("intake.review.noProvenance")}</p>;
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.provenanceBoundary")}</p>
      <pre>{JSON.stringify(summary, null, 2)}</pre>
    </div>
  );
}
