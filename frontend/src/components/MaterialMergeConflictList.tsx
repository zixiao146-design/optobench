import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface MaterialMergeConflictListProps {
  conflicts: Record<string, unknown>[];
}

export function MaterialMergeConflictList({ conflicts }: MaterialMergeConflictListProps) {
  const { t } = useI18n();
  if (!conflicts.length) {
    return <EmptyState title={t("intake.materialConflicts.emptyTitle")} message={t("intake.materialConflicts.emptyMessage")} />;
  }
  return (
    <ul className="compact-list">
      {conflicts.map((conflict, index) => (
        <li key={index}>
          <div className="timeline-heading">
            <strong>{String(conflict.name || conflict.user_record || "material conflict")}</strong>
            <BoundaryBadge tone="notice">{t("intake.materialConflicts.warning")}</BoundaryBadge>
          </div>
          <pre>{JSON.stringify(conflict, null, 2)}</pre>
        </li>
      ))}
    </ul>
  );
}
