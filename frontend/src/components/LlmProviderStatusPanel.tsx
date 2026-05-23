import type { LlmProvidersResponse } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface LlmProviderStatusPanelProps {
  providers?: LlmProvidersResponse;
}

export function LlmProviderStatusPanel({ providers }: LlmProviderStatusPanelProps) {
  const { t } = useI18n();
  if (!providers) {
    return <EmptyState title={t("intake.llm.emptyTitle")} message={t("intake.llm.emptyMessage")} />;
  }
  return (
    <section className="page-panel wide">
      <div className="page-title">
        <span>{t("intake.llm.kicker")}</span>
        <h3>{t("intake.llm.title")}</h3>
        <p>{t("intake.llm.description")}</p>
      </div>
      <div className="boundary-row">
        <BoundaryBadge>{t("intake.badge.noLlm")}</BoundaryBadge>
        <BoundaryBadge tone="notice">{t("intake.llm.noKey")}</BoundaryBadge>
      </div>
      <p className="inline-boundary">{t("intake.llm.defaultOff")}</p>
      <div className="material-grid">
        {providers.providers.map((provider) => (
          <article className="material-card" key={provider.provider}>
            <span>{provider.default ? t("intake.llm.defaultProvider") : t("intake.llm.optInProvider")}</span>
            <h3>{provider.provider}</h3>
            {provider.profile ? <p>{provider.profile}</p> : null}
            {provider.configured_model || provider.model ? <p>{provider.configured_model || provider.model}</p> : null}
            {provider.api_key_env_name || provider.api_key_env ? (
              <code>{provider.api_key_env_name || provider.api_key_env}</code>
            ) : (
              <p>{t("intake.llm.noEnv")}</p>
            )}
            {provider.base_url_env_name ? <p>{provider.base_url_env_name}</p> : null}
            {provider.requires?.length ? <p>{provider.requires.join(", ")}</p> : null}
            {provider.notes?.length ? <p>{provider.notes.join(" ")}</p> : null}
            {provider.warnings?.length ? <p>{provider.warnings.join(" ")}</p> : null}
            {provider.provider === "qwen_dashscope" ? <p>{t("intake.llm.qwenNote")}</p> : null}
          </article>
        ))}
      </div>
    </section>
  );
}
