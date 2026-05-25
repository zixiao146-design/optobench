import type { HandoffReadiness, HandoffReadinessPath, HandoffReadinessStatus } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";

interface HandoffReadinessSummaryProps {
  readiness?: HandoffReadiness;
}

const PATHS: Array<{ key: keyof Pick<HandoffReadiness, "validate_preview" | "adapter_preview" | "workflow_plan">; labelKey: string }> = [
  { key: "validate_preview", labelKey: "intake.handoff.validate" },
  { key: "adapter_preview", labelKey: "intake.handoff.adapter" },
  { key: "workflow_plan", labelKey: "intake.handoff.workflow" },
];

const STATUS_TONE: Record<HandoffReadinessStatus, "safe" | "notice" | "neutral"> = {
  ok: "safe",
  warn: "notice",
  blocked: "notice",
  not_applicable: "neutral",
  error: "notice",
};

export function HandoffReadinessSummary({ readiness }: HandoffReadinessSummaryProps) {
  const { t } = useI18n();
  if (!readiness) {
    return <p className="muted">{t("intake.handoff.empty")}</p>;
  }

  return (
    <section className="intake-stack">
      <div className="panel-heading">
        <h3>{t("intake.handoff.title")}</h3>
        <BoundaryBadge tone="notice">{t("intake.handoff.source")}</BoundaryBadge>
      </div>
      <p className="inline-boundary">{t("intake.handoff.boundary")}</p>
      <div className="status-grid compact-grid">
        {PATHS.map(({ key, labelKey }) => (
          <HandoffStatusCard key={key} title={t(labelKey)} path={readiness[key]} />
        ))}
      </div>
      <p className="inline-boundary">{t("intake.handoff.safety")}</p>
    </section>
  );
}

function HandoffStatusCard({ title, path }: { title: string; path: HandoffReadinessPath }) {
  const { t } = useI18n();
  const status = path.status;
  return (
    <div>
      <span>{title}</span>
      <strong>
        <BoundaryBadge tone={STATUS_TONE[status]}>{t(`intake.handoff.status.${status}`)}</BoundaryBadge>
      </strong>
      {path.target_adapter ? <p className="muted">{`${t("intake.handoff.targetAdapter")}: ${path.target_adapter}`}</p> : null}
      {path.workflow_plan_input_source ? (
        <p className="muted">{`${t("intake.handoff.inputSource")}: ${path.workflow_plan_input_source}`}</p>
      ) : null}
      <HandoffBlockerList title={t("intake.handoff.missingFields")} items={path.missing_fields} />
      <HandoffBlockerList title={t("intake.handoff.blockers")} items={path.blockers} />
      <HandoffBlockerList title={t("intake.handoff.warnings")} items={path.warnings} />
      <HandoffNextActions actions={path.recommended_next_actions} />
    </div>
  );
}

function HandoffBlockerList({ title, items }: { title: string; items: string[] }) {
  if (!items?.length) return null;
  return (
    <div className="mini-list">
      <span>{title}</span>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function HandoffNextActions({ actions }: { actions: string[] }) {
  const { t } = useI18n();
  if (!actions?.length) return null;
  return (
    <div className="mini-list">
      <span>{t("intake.handoff.nextActions")}</span>
      <ul>
        {actions.map((action) => (
          <li key={action}>{action}</li>
        ))}
      </ul>
    </div>
  );
}
