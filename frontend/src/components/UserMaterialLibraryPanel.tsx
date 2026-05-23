import { useState } from "react";
import type {
  UserMaterialFormat,
  UserMaterialLibraryMergeResponse,
  UserMaterialLibraryRequest,
  UserMaterialLibraryValidateResponse,
} from "../api/types";
import { useI18n } from "../i18n/useI18n";
import { BoundaryBadge } from "./BoundaryBadge";
import { UserMaterialInput } from "./UserMaterialInput";
import { UserMaterialValidationResult } from "./UserMaterialValidationResult";

interface UserMaterialLibraryPanelProps {
  validateResult?: UserMaterialLibraryValidateResponse;
  mergeResult?: UserMaterialLibraryMergeResponse;
  onValidate: (request: UserMaterialLibraryRequest) => void;
  onMerge: (request: UserMaterialLibraryRequest) => void;
  loading: boolean;
}

const SAMPLE_MATERIAL_JSON = JSON.stringify(
  [
    {
      name: "UserGlassX",
      aliases: ["ugx"],
      wavelength_min_nm: 400,
      wavelength_max_nm: 900,
      n: 1.52,
      k: 0,
      source_note: "User pasted lab note",
    },
    {
      name: "SiO2",
      n: 1.46,
      source_note: "User override candidate, must verify",
    },
  ],
  null,
  2,
);

export function UserMaterialLibraryPanel({
  validateResult,
  mergeResult,
  onValidate,
  onMerge,
  loading,
}: UserMaterialLibraryPanelProps) {
  const { t } = useI18n();
  const [format, setFormat] = useState<UserMaterialFormat>("json");
  const [text, setText] = useState(SAMPLE_MATERIAL_JSON);
  return (
    <section className="page-panel wide">
      <div className="page-title">
        <span>{t("intake.materialLibrary.kicker")}</span>
        <h3>{t("intake.materialLibrary.title")}</h3>
        <p>{t("intake.materialLibrary.description")}</p>
      </div>
      <div className="boundary-row">
        <BoundaryBadge tone="notice">{t("intake.materialRefs.mustVerify")}</BoundaryBadge>
        <BoundaryBadge>{t("intake.badge.noUpload")}</BoundaryBadge>
        <BoundaryBadge>{t("intake.badge.noSolver")}</BoundaryBadge>
      </div>
      <UserMaterialInput
        text={text}
        format={format}
        onTextChange={setText}
        onFormatChange={setFormat}
        onValidate={onValidate}
        onMerge={onMerge}
        loading={loading}
      />
      <UserMaterialValidationResult validateResult={validateResult} mergeResult={mergeResult} />
    </section>
  );
}
