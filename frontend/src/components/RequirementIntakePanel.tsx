import { useEffect, useState } from "react";
import type { MaterialSourceMode, RequirementIntakeRequest, RequirementLanguageHint } from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";

interface RequirementIntakePanelProps {
  initialText: string;
  onSubmit: (request: RequirementIntakeRequest) => void;
  loading: boolean;
}

export function RequirementIntakePanel({ initialText, onSubmit, loading }: RequirementIntakePanelProps) {
  const { t } = useI18n();
  const [text, setText] = useState(initialText);
  const [languageHint, setLanguageHint] = useState<RequirementLanguageHint>("auto");
  const [materialSourceMode, setMaterialSourceMode] = useState<MaterialSourceMode>("builtin");
  const [useRag, setUseRag] = useState(true);
  const [useExternalLlm, setUseExternalLlm] = useState(false);
  const [includeUserMaterialDetails, setIncludeUserMaterialDetails] = useState(false);
  const [llmProvider, setLlmProvider] = useState<"env" | "mock_openai_compatible">("env");
  const [topK, setTopK] = useState(5);

  useEffect(() => {
    setText(initialText);
  }, [initialText]);

  function submit() {
    onSubmit({
      text,
      language_hint: languageHint,
      material_source_mode: materialSourceMode,
      use_rag: useRag,
      use_external_llm: useExternalLlm,
      include_user_material_details_for_llm: useExternalLlm && includeUserMaterialDetails,
      llm_provider: llmProvider,
      top_k_context: topK,
    });
  }

  function loadEnglish() {
    setText("Design a Si waveguide at 1550 nm with SiO2 cladding and suggest missing simulation parameters.");
    setLanguageHint("en");
  }

  function loadChinese() {
    setText("设计一个 1550nm 的硅波导，包层 SiO2，如果缺参数请提问。");
    setLanguageHint("zh");
  }

  return (
    <section className="page-panel wide">
      <h3>{t("intake.form.title")}</h3>
      <label htmlFor="requirement-intake-text">{t("intake.form.textLabel")}</label>
      <textarea
        id="requirement-intake-text"
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <div className="inline-controls">
        <button type="button" className="secondary-button no-margin" onClick={loadEnglish}>
          {t("intake.form.loadEnglish")}
        </button>
        <button type="button" className="secondary-button" onClick={loadChinese}>
          {t("intake.form.loadChinese")}
        </button>
      </div>
      <div className="form-grid">
        <div>
          <label htmlFor="requirement-language-hint">{t("intake.form.languageHint")}</label>
          <select
            id="requirement-language-hint"
            value={languageHint}
            onChange={(event) => setLanguageHint(event.target.value as RequirementLanguageHint)}
          >
            <option value="auto">{t("intake.form.language.auto")}</option>
            <option value="en">English</option>
            <option value="zh">中文</option>
          </select>
        </div>
        <div>
          <label htmlFor="requirement-material-mode">{t("intake.form.materialMode")}</label>
          <select
            id="requirement-material-mode"
            value={materialSourceMode}
            onChange={(event) => setMaterialSourceMode(event.target.value as MaterialSourceMode)}
          >
            <option value="builtin">builtin</option>
            <option value="user">user</option>
            <option value="merged">merged</option>
          </select>
        </div>
        <div>
          <label htmlFor="requirement-rag-topk">{t("intake.form.topK")}</label>
          <select
            id="requirement-rag-topk"
            value={topK}
            onChange={(event) => setTopK(Number(event.target.value))}
          >
            {[3, 5, 8, 10].map((value) => (
              <option value={value} key={value}>{value}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="requirement-llm-provider">{t("intake.form.llmProvider")}</label>
          <select
            id="requirement-llm-provider"
            value={llmProvider}
            onChange={(event) => setLlmProvider(event.target.value as "env" | "mock_openai_compatible")}
          >
            <option value="env">env</option>
            <option value="mock_openai_compatible">mock_openai_compatible</option>
          </select>
        </div>
      </div>
      <div className="toggle-row">
        <label className="check-label">
          <input
            type="checkbox"
            checked={useRag}
            onChange={(event) => setUseRag(event.target.checked)}
          />
          {t("intake.form.useRag")}
        </label>
        <label className="check-label">
          <input
            type="checkbox"
            checked={useExternalLlm}
            onChange={(event) => setUseExternalLlm(event.target.checked)}
          />
          {t("intake.form.useExternalLlm")}
        </label>
        <label className="check-label">
          <input
            type="checkbox"
            checked={includeUserMaterialDetails}
            disabled={!useExternalLlm}
            onChange={(event) => setIncludeUserMaterialDetails(event.target.checked)}
          />
          {t("intake.form.includeUserMaterialDetails")}
        </label>
      </div>
      <div className={useExternalLlm ? "warning-panel" : "inline-boundary"}>
        <strong>{t("intake.form.llmWarningTitle")}</strong>
        <p>{t("intake.form.llmWarning")}</p>
        {useExternalLlm ? <p>{t("intake.form.llmConfirmation")}</p> : null}
      </div>
      <div className="boundary-row">
        <BoundaryBadge>{t("intake.badge.noSolver")}</BoundaryBadge>
        <BoundaryBadge>{t("intake.badge.noUpload")}</BoundaryBadge>
        <BoundaryBadge>{t("intake.badge.noRelease")}</BoundaryBadge>
        <BoundaryBadge tone="notice">{t("intake.badge.preview")}</BoundaryBadge>
      </div>
      <button
        type="button"
        onClick={submit}
        disabled={loading || text.trim().length === 0}
      >
        {loading ? t("intake.form.running") : t("intake.form.submit")}
      </button>
    </section>
  );
}
