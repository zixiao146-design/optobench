import type { UserMaterialLibraryMergeResponse, UserMaterialLibraryValidateResponse } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";
import { MaterialMergeConflictList } from "./MaterialMergeConflictList";

interface UserMaterialValidationResultProps {
  validateResult?: UserMaterialLibraryValidateResponse;
  mergeResult?: UserMaterialLibraryMergeResponse;
}

export function UserMaterialValidationResult({ validateResult, mergeResult }: UserMaterialValidationResultProps) {
  const { t } = useI18n();
  if (!validateResult && !mergeResult) {
    return <EmptyState title={t("intake.materialLibrary.emptyTitle")} message={t("intake.materialLibrary.emptyMessage")} />;
  }
  const records = validateResult?.records || [];
  return (
    <div className="intake-stack">
      <div className="boundary-row compact-left">
        <BoundaryBadge tone="notice">{t("intake.materialRefs.mustVerify")}</BoundaryBadge>
        {validateResult ? <BoundaryBadge>{validateResult.valid ? "valid" : "invalid"}</BoundaryBadge> : null}
        {mergeResult ? <BoundaryBadge tone="neutral">{`${mergeResult.merged_count} merged`}</BoundaryBadge> : null}
      </div>
      {records.length ? (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>{t("intake.materialLibrary.name")}</th>
                <th>{t("intake.materialLibrary.range")}</th>
                <th>n / k</th>
                <th>{t("intake.materialLibrary.provenance")}</th>
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={`${record.name}-${record.provenance}`}>
                  <td>
                    <strong>{record.name}</strong>
                    <span>{record.aliases.join(", ") || "—"}</span>
                    <span>{record.source_note || ""}</span>
                  </td>
                  <td>
                    {record.wavelength_min_nm ?? "?"}–{record.wavelength_max_nm ?? "?"} nm
                  </td>
                  <td>
                    n={record.n ?? "?"} / k={record.k ?? "?"}
                  </td>
                  <td>
                    {record.provenance}
                    <span>{record.user_must_verify ? "user_must_verify=true" : ""}</span>
                    {record.warnings.map((warning) => (
                      <span key={warning}>{warning}</span>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {mergeResult ? (
        <div className="status-grid compact-grid">
          <div>
            <span>{t("intake.materialLibrary.builtinCount")}</span>
            <strong>{mergeResult.builtin_count}</strong>
          </div>
          <div>
            <span>{t("intake.materialLibrary.userCount")}</span>
            <strong>{mergeResult.user_count}</strong>
          </div>
          <div>
            <span>{t("intake.materialLibrary.mergedCount")}</span>
            <strong>{mergeResult.merged_count}</strong>
          </div>
        </div>
      ) : null}
      <MaterialMergeConflictList conflicts={mergeResult?.conflicts || []} />
    </div>
  );
}
