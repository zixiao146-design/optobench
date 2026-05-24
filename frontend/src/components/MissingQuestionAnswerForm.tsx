import { useMemo, useState } from "react";
import type { RequirementAnswer, RequirementIntakeResult } from "../api/types";
import { useI18n } from "../i18n/useI18n";

interface AnswerPrompt {
  question_id: string;
  field_name: string;
  label: string;
  source: "missing_inputs" | "recommended_questions";
}

interface MissingQuestionAnswerFormProps {
  intake?: RequirementIntakeResult;
  loading?: boolean;
  onSubmit: (payload: { answers: RequirementAnswer[]; target_adapter?: string | null }) => void;
}

function slug(value: string): string {
  return value.toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "");
}

function fieldFromQuestion(question: string): string {
  const lowered = question.toLowerCase();
  if (/(geometry|dimension|尺寸|几何)/.test(lowered)) return "geometry_or_dimensions";
  if (/(boundary|边界)/.test(lowered)) return "boundary_conditions";
  if (/(source|光源)/.test(lowered)) return "source_type";
  if (/(monitor|observable|输出|观测|监视)/.test(lowered)) return "output_observable_or_monitor";
  if (/(mesh|resolution|网格|分辨率)/.test(lowered)) return "mesh_resolution";
  if (/(wavelength|波长)/.test(lowered)) return "wavelength_range";
  if (/(material|材料|refractive|n\/k)/.test(lowered)) return "material_system";
  return "review_notes";
}

function promptsFromIntake(intake?: RequirementIntakeResult): AnswerPrompt[] {
  if (!intake) return [];
  const prompts: AnswerPrompt[] = [];
  for (const missing of intake.missing_inputs || []) {
    prompts.push({
      question_id: `missing:${slug(missing)}`,
      field_name: missing,
      label: missing,
      source: "missing_inputs",
    });
  }
  (intake.recommended_questions || []).forEach((question, index) => {
    prompts.push({
      question_id: `question:${index}`,
      field_name: fieldFromQuestion(question),
      label: question,
      source: "recommended_questions",
    });
  });
  const seen = new Set<string>();
  return prompts.filter((prompt) => {
    const key = `${prompt.field_name}:${prompt.label}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

export function MissingQuestionAnswerForm({ intake, loading = false, onSubmit }: MissingQuestionAnswerFormProps) {
  const { t } = useI18n();
  const prompts = useMemo(() => promptsFromIntake(intake), [intake]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [targetAdapter, setTargetAdapter] = useState("");

  function update(questionId: string, value: string) {
    setValues((current) => ({ ...current, [questionId]: value }));
  }

  function submit() {
    const answers = prompts
      .map((prompt) => ({
        question_id: prompt.question_id,
        field_name: prompt.field_name,
        value: values[prompt.question_id]?.trim() || null,
        status: values[prompt.question_id]?.trim() ? "user_provided" : "skipped",
        provenance: "user_answer",
      }))
      .filter((answer) => answer.value !== null) as RequirementAnswer[];
    onSubmit({ answers, target_adapter: targetAdapter || null });
  }

  return (
    <div className="intake-stack">
      <p className="inline-boundary">{t("intake.review.formBoundary")}</p>
      {!prompts.length ? <p className="muted">{t("intake.review.noQuestions")}</p> : null}
      {prompts.map((prompt) => (
        <label key={prompt.question_id}>
          {prompt.label}
          <span className="muted"> {prompt.field_name}</span>
          <input
            value={values[prompt.question_id] || ""}
            onChange={(event) => update(prompt.question_id, event.target.value)}
            placeholder={t("intake.review.answerPlaceholder")}
          />
        </label>
      ))}
      <label>
        {t("intake.review.targetAdapter")}
        <select value={targetAdapter} onChange={(event) => setTargetAdapter(event.target.value)}>
          <option value="">{t("intake.review.noAdapter")}</option>
          <option value="meep">meep</option>
          <option value="mpb">mpb</option>
          <option value="gmsh">gmsh</option>
          <option value="elmer">elmer</option>
          <option value="optiland">optiland</option>
        </select>
      </label>
      <button type="button" onClick={submit} disabled={loading || !intake}>
        {loading ? t("intake.review.applying") : t("intake.review.apply")}
      </button>
    </div>
  );
}
