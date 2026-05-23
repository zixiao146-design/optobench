import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { EmptyState } from "./EmptyState";

interface LlmAuditPanelProps {
  audit?: Record<string, unknown> | null;
  redactedPromptPreview?: string | null;
}

export function LlmAuditPanel({ audit, redactedPromptPreview }: LlmAuditPanelProps) {
  const { t } = useI18n();
  if (!audit && !redactedPromptPreview) {
    return <EmptyState title={t("intake.llmAudit.emptyTitle")} message={t("intake.llmAudit.emptyMessage")} />;
  }
  const warnings = Array.isArray(audit?.warnings) ? audit.warnings : [];
  return (
    <section className="page-panel wide">
      <div className="page-title">
        <span>{t("intake.llmAudit.kicker")}</span>
        <h3>{t("intake.llmAudit.title")}</h3>
        <p>{t("intake.llmAudit.description")}</p>
      </div>
      <div className="status-grid compact-grid">
        {["called", "blocked_reason", "provider", "model", "network_call_performed", "user_material_details_included"].map((key) => (
          <div key={key}>
            <span>{key}</span>
            <strong>{String(audit?.[key] ?? "—")}</strong>
          </div>
        ))}
      </div>
      <div className="boundary-row">
        <BoundaryBadge>{t("intake.llmAudit.redacted")}</BoundaryBadge>
        <BoundaryBadge tone="notice">{t("intake.draft.llmBoundary")}</BoundaryBadge>
      </div>
      {warnings.length ? (
        <ul className="compact-list">
          {warnings.map((warning, index) => <li key={`${warning}-${index}`}>{String(warning)}</li>)}
        </ul>
      ) : null}
      {redactedPromptPreview ? (
        <details className="prompt-preview">
          <summary>{t("intake.llmAudit.promptPreview")}</summary>
          <pre>{redactedPromptPreview}</pre>
        </details>
      ) : null}
    </section>
  );
}
