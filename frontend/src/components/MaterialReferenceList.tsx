import type { MaterialReference } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface MaterialReferenceListProps {
  references: MaterialReference[];
}

export function MaterialReferenceList({ references }: MaterialReferenceListProps) {
  const { t } = useI18n();
  if (!references.length) {
    return <EmptyState title={t("intake.materialRefs.emptyTitle")} message={t("intake.materialRefs.emptyMessage")} />;
  }
  return (
    <ul className="compact-list">
      {references.map((reference, index) => (
        <li key={`${reference.name}-${index}`}>
          <strong>{reference.name}</strong>
          <span>{reference.source}</span>
          <span>{reference.provenance}</span>
          <div className="boundary-row compact-left">
            <BoundaryBadge tone={reference.status === "confirmed" ? "safe" : "notice"}>
              {reference.status}
            </BoundaryBadge>
            <BoundaryBadge tone="notice">
              {reference.user_must_verify ? t("intake.materialRefs.mustVerify") : t("intake.materialRefs.review")}
            </BoundaryBadge>
          </div>
          {reference.note ? <p>{reference.note}</p> : null}
        </li>
      ))}
    </ul>
  );
}
