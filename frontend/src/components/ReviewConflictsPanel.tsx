import { useI18n } from "../i18n/useI18n";
import { EmptyState } from "./EmptyState";

interface ReviewConflictsPanelProps {
  conflicts?: Record<string, unknown>[];
  unmappedAnswers?: Record<string, unknown>[];
}

export function ReviewConflictsPanel({ conflicts = [], unmappedAnswers = [] }: ReviewConflictsPanelProps) {
  const { t } = useI18n();
  if (!conflicts.length && !unmappedAnswers.length) {
    return <EmptyState title={t("intake.review.noConflicts")} message={t("intake.review.noConflictsMessage")} />;
  }
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.conflictBoundary")}</p>
      {conflicts.length ? (
        <div>
          <strong>{t("intake.review.conflicts")}</strong>
          <pre>{JSON.stringify(conflicts, null, 2)}</pre>
        </div>
      ) : null}
      {unmappedAnswers.length ? (
        <div>
          <strong>{t("intake.review.unmapped")}</strong>
          <pre>{JSON.stringify(unmappedAnswers, null, 2)}</pre>
        </div>
      ) : null}
    </div>
  );
}
