import type { RetrievedContext } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface RagContextListProps {
  contexts: RetrievedContext[];
}

export function RagContextList({ contexts }: RagContextListProps) {
  const { t } = useI18n();
  if (!contexts.length) {
    return <EmptyState title={t("intake.rag.emptyTitle")} message={t("intake.rag.emptyMessage")} />;
  }
  return (
    <ul className="compact-list">
      {contexts.map((context) => (
        <li key={`${context.source_id}-${context.provenance}`}>
          <div className="timeline-heading">
            <strong>{context.title}</strong>
            <BoundaryBadge tone="neutral">{context.score.toFixed(3)}</BoundaryBadge>
          </div>
          <code>{context.source_id}</code>
          <p>{context.snippet}</p>
          <span>{context.provenance}</span>
          {Object.keys(context.metadata || {}).length ? (
            <pre>{JSON.stringify(context.metadata, null, 2)}</pre>
          ) : null}
        </li>
      ))}
    </ul>
  );
}
