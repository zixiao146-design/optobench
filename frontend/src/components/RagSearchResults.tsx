import type { RagSearchResponse } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { EmptyState } from "./EmptyState";
import { RagContextList } from "./RagContextList";

interface RagSearchResultsProps {
  result?: RagSearchResponse;
}

export function RagSearchResults({ result }: RagSearchResultsProps) {
  const { t } = useI18n();
  if (!result) {
    return <EmptyState title={t("intake.ragSearch.emptyTitle")} message={t("intake.ragSearch.emptyMessage")} />;
  }
  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.ragSearch.boundary")}</p>
      <p>
        <strong>{t("intake.ragSearch.mode")}:</strong> {result.retrieval_mode}
      </p>
      <RagContextList contexts={result.contexts} />
    </div>
  );
}
