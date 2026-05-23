import type { ExtractedConstraint } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface ConstraintTableProps {
  constraints: ExtractedConstraint[];
}

function displayValue(value: ExtractedConstraint["value"]): string {
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

export function ConstraintTable({ constraints }: ConstraintTableProps) {
  const { t } = useI18n();
  if (!constraints.length) {
    return <EmptyState title={t("intake.constraints.emptyTitle")} message={t("intake.constraints.emptyMessage")} />;
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>{t("intake.constraints.name")}</th>
            <th>{t("intake.constraints.value")}</th>
            <th>{t("intake.constraints.status")}</th>
            <th>{t("intake.constraints.provenance")}</th>
          </tr>
        </thead>
        <tbody>
          {constraints.map((constraint, index) => (
            <tr key={`${constraint.name}-${index}`}>
              <td>
                <strong>{constraint.name}</strong>
                {constraint.note ? <span>{constraint.note}</span> : null}
              </td>
              <td>
                {displayValue(constraint.value)} {constraint.unit || ""}
              </td>
              <td>
                <BoundaryBadge tone={constraint.status === "confirmed" ? "safe" : "notice"}>
                  {constraint.status}
                </BoundaryBadge>
              </td>
              <td>
                <code>{constraint.provenance}</code>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
