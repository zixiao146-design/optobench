import { useI18n } from "../i18n/useI18n";
import { EmptyState } from "./EmptyState";

interface MissingInputQuestionsProps {
  missingInputs: string[];
  questions: string[];
}

export function MissingInputQuestions({ missingInputs, questions }: MissingInputQuestionsProps) {
  const { t } = useI18n();
  if (!missingInputs.length && !questions.length) {
    return <EmptyState title={t("intake.missing.emptyTitle")} message={t("intake.missing.emptyMessage")} />;
  }
  return (
    <div className="intake-stack">
      {missingInputs.length ? (
        <div>
          <strong>{t("intake.missing.inputs")}</strong>
          <ul className="compact-list">
            {missingInputs.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {questions.length ? (
        <div>
          <strong>{t("intake.missing.questions")}</strong>
          <ul className="compact-list">
            {questions.map((question) => (
              <li key={question}>{question}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
