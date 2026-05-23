import { useState } from "react";
import type { RagSearchRequest, RagSearchResponse } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { RagSearchResults } from "./RagSearchResults";

interface RagSearchPanelProps {
  result?: RagSearchResponse;
  onSearch: (request: RagSearchRequest) => void;
  loading: boolean;
}

export function RagSearchPanel({ result, onSearch, loading }: RagSearchPanelProps) {
  const { t } = useI18n();
  const [query, setQuery] = useState("Si waveguide 1550 nm silica cladding");
  const [topK, setTopK] = useState(5);
  return (
    <section className="page-panel wide">
      <div className="page-title">
        <span>{t("intake.ragSearch.kicker")}</span>
        <h3>{t("intake.ragSearch.title")}</h3>
        <p>{t("intake.ragSearch.description")}</p>
      </div>
      <div className="boundary-row">
        <BoundaryBadge>{t("intake.badge.noLlm")}</BoundaryBadge>
        <BoundaryBadge tone="notice">{t("intake.ragSearch.notProof")}</BoundaryBadge>
      </div>
      <label htmlFor="rag-search-query">{t("intake.ragSearch.query")}</label>
      <input
        id="rag-search-query"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <label htmlFor="rag-search-topk">{t("intake.form.topK")}</label>
      <select
        id="rag-search-topk"
        value={topK}
        onChange={(event) => setTopK(Number(event.target.value))}
      >
        {[3, 5, 8, 10].map((value) => (
          <option value={value} key={value}>{value}</option>
        ))}
      </select>
      <button
        type="button"
        onClick={() => onSearch({ query, top_k: topK })}
        disabled={loading || query.trim().length === 0}
      >
        {loading ? t("intake.ragSearch.searching") : t("intake.ragSearch.search")}
      </button>
      <RagSearchResults result={result} />
    </section>
  );
}
