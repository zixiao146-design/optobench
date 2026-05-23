import { useI18n } from "../i18n/useI18n";
import { EmptyState } from "./EmptyState";

interface LlmConflictPanelProps {
  conflicts?: unknown[];
}

export function LlmConflictPanel({ conflicts = [] }: LlmConflictPanelProps) {
  const { t } = useI18n();
  if (!conflicts.length) {
    return <EmptyState title={t("intake.conflicts.emptyTitle")} message={t("intake.conflicts.emptyMessage")} />;
  }
  return (
    <section className="page-panel">
      <h3>{t("intake.conflicts.title")}</h3>
      <p className="inline-boundary">{t("intake.conflicts.boundary")}</p>
      <div className="intake-stack">
        {conflicts.map((conflict, index) => (
          <article className="warning-card" key={index}>
            <pre>{JSON.stringify(conflict, null, 2)}</pre>
          </article>
        ))}
      </div>
    </section>
  );
}
