import { useI18n } from "../i18n/useI18n";

interface ReviewSafetyFlagsProps {
  flags?: Record<string, boolean>;
}

const REQUIRED_FLAGS = [
  "external_llm_called",
  "new_external_llm_call_performed",
  "external_solver_executed",
  "upload_performed",
  "tag_or_release_action_performed",
  "production_grade_validation_claimed",
  "formal_convergence_proof_claimed",
  "optical_correctness_claimed",
];

export function ReviewSafetyFlags({ flags }: ReviewSafetyFlagsProps) {
  const { t } = useI18n();
  const payload = flags || {};
  return (
    <div className="status-grid compact-grid safety-flag-grid">
      {REQUIRED_FLAGS.map((key) => (
        <div key={key}>
          <span>{key}</span>
          <strong>{String(payload[key] ?? false)}</strong>
        </div>
      ))}
      <p className="inline-boundary">{t("intake.review.safetyBoundary")}</p>
    </div>
  );
}
