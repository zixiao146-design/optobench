import type { UserMaterialFormat, UserMaterialLibraryRequest } from "../api/types";
import { useI18n } from "../i18n/useI18n";

interface UserMaterialInputProps {
  text: string;
  format: UserMaterialFormat;
  onTextChange: (text: string) => void;
  onFormatChange: (format: UserMaterialFormat) => void;
  onValidate: (request: UserMaterialLibraryRequest) => void;
  onMerge: (request: UserMaterialLibraryRequest) => void;
  loading: boolean;
}

function payloadFromText(text: string, _format: UserMaterialFormat): unknown {
  return text;
}

export function UserMaterialInput({
  text,
  format,
  onTextChange,
  onFormatChange,
  onValidate,
  onMerge,
  loading,
}: UserMaterialInputProps) {
  const { t } = useI18n();

  function buildRequest(): UserMaterialLibraryRequest {
    return {
      payload: payloadFromText(text, format),
      format,
    };
  }

  return (
    <div>
      <label htmlFor="user-material-format">{t("intake.materialLibrary.format")}</label>
      <select
        id="user-material-format"
        value={format}
        onChange={(event) => onFormatChange(event.target.value as UserMaterialFormat)}
      >
        <option value="json">json</option>
        <option value="csv">csv</option>
        <option value="text">text</option>
      </select>
      <label htmlFor="user-material-payload">{t("intake.materialLibrary.input")}</label>
      <textarea
        id="user-material-payload"
        value={text}
        onChange={(event) => onTextChange(event.target.value)}
      />
      <p className="inline-boundary">{t("intake.materialLibrary.boundary")}</p>
      <button
        type="button"
        onClick={() => onValidate(buildRequest())}
        disabled={loading || text.trim().length === 0}
      >
        {t("intake.materialLibrary.validate")}
      </button>
      <button
        type="button"
        className="secondary-button"
        onClick={() => onMerge(buildRequest())}
        disabled={loading || text.trim().length === 0}
      >
        {t("intake.materialLibrary.merge")}
      </button>
    </div>
  );
}
