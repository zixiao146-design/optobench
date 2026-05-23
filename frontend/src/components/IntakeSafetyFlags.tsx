import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";

interface IntakeSafetyFlagsProps {
  flags?: Record<string, boolean>;
}

const DEFAULT_FLAGS: Record<string, boolean> = {
  external_llm_called: false,
  external_solver_executed: false,
  upload_performed: false,
  tag_or_release_action_performed: false,
  production_grade_validation_claimed: false,
  formal_convergence_proof_claimed: false,
  optical_correctness_claimed: false,
};

export function IntakeSafetyFlags({ flags }: IntakeSafetyFlagsProps) {
  const { t } = useI18n();
  const merged = { ...DEFAULT_FLAGS, ...(flags || {}) };
  return (
    <div className="safety-flag-grid">
      {Object.entries(merged).map(([key, value]) => (
        <div key={key}>
          <span>{key}</span>
          <BoundaryBadge tone={value ? "notice" : "safe"}>
            {value ? t("intake.safety.true") : t("intake.safety.false")}
          </BoundaryBadge>
        </div>
      ))}
    </div>
  );
}
