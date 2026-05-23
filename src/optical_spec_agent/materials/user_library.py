"""User-provided material library preview helpers."""

from __future__ import annotations

import csv
import io
import json
import re
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field


class UserMaterialRecord(BaseModel):
    name: str
    aliases: list[str] = Field(default_factory=list)
    wavelength_min_nm: float | None = None
    wavelength_max_nm: float | None = None
    n: float | None = None
    k: float | None = None
    source_note: str | None = None
    provenance: Literal["user_uploaded", "user_pasted"] = "user_uploaded"
    user_must_verify: bool = True
    warnings: list[str] = Field(default_factory=list)


class UserMaterialValidationResult(BaseModel):
    valid: bool = True
    records: list[UserMaterialRecord] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    preview_only: bool = True
    user_must_verify: bool = True


class MaterialLibraryMergeResult(BaseModel):
    builtin_count: int
    user_count: int
    merged_count: int
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    records: list[dict[str, Any]] = Field(default_factory=list)
    preview_only: bool = True
    user_must_verify: bool = True


def parse_user_material_json(payload: Any) -> list[UserMaterialRecord]:
    """Parse JSON material records from a string, dict, or list."""

    if isinstance(payload, str):
        payload = json.loads(payload)
    if isinstance(payload, dict) and isinstance(payload.get("materials"), list):
        items = payload["materials"]
    elif isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = [payload]
    else:
        raise ValueError("User material JSON must be an object, list, or {'materials': [...]} payload.")
    return [_record_from_mapping(item, provenance="user_uploaded") for item in items]


def parse_user_material_csv(text: str) -> list[UserMaterialRecord]:
    """Parse CSV text with columns such as name, aliases, n, k, wavelength_min_nm."""

    reader = csv.DictReader(io.StringIO(text.strip()))
    if not reader.fieldnames:
        raise ValueError("User material CSV requires a header row.")
    return [_record_from_mapping(row, provenance="user_uploaded") for row in reader]


def parse_user_material_text(text: str) -> list[UserMaterialRecord]:
    """Parse pasted line-oriented material notes.

    This intentionally handles only simple design-assist patterns such as
    ``CustomGlass n=1.52 k=0.0 400-700nm``. Anything richer should be uploaded
    as JSON/CSV and verified by the user.
    """

    records: list[UserMaterialRecord] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        name_match = re.match(r"(?P<name>[A-Za-z0-9_.+\- ]+)", line)
        raw_name = name_match.group("name").strip() if name_match else "user_material"
        name = re.split(r"\s+[nk]\s*=", line, maxsplit=1, flags=re.IGNORECASE)[0].strip()
        if not name:
            name = raw_name
        n_val = _find_float(line, r"\bn\s*=\s*([0-9]+(?:\.[0-9]+)?)")
        k_val = _find_float(line, r"\bk\s*=\s*([0-9]+(?:\.[0-9]+)?)")
        range_match = re.search(
            r"([0-9]+(?:\.[0-9]+)?)\s*[-:]\s*([0-9]+(?:\.[0-9]+)?)\s*(nm|nanometer|nanometers)",
            line,
            flags=re.IGNORECASE,
        )
        warnings: list[str] = []
        wavelength_min_nm = wavelength_max_nm = None
        if range_match:
            wavelength_min_nm = float(range_match.group(1))
            wavelength_max_nm = float(range_match.group(2))
        else:
            warnings.append("Missing wavelength range; user must verify material validity band.")
        if n_val is None and k_val is None:
            warnings.append("Missing n/k values; user must verify optical constants.")
        records.append(
            UserMaterialRecord(
                name=name or "user_material",
                n=n_val,
                k=k_val,
                wavelength_min_nm=wavelength_min_nm,
                wavelength_max_nm=wavelength_max_nm,
                source_note="Parsed from pasted text; preview/design-assist only.",
                provenance="user_pasted",
                warnings=warnings,
            )
        )
    return records


def validate_user_material_records(records: Iterable[UserMaterialRecord]) -> UserMaterialValidationResult:
    warnings: list[str] = []
    errors: list[str] = []
    normalized: list[UserMaterialRecord] = []
    seen: set[str] = set()
    for record in records:
        rec = record.model_copy(update={"user_must_verify": True})
        if not rec.name.strip():
            errors.append("Material name must be non-empty.")
        key = _normalize(rec.name)
        if key in seen:
            warnings.append(f"Duplicate user material name: {rec.name}")
        seen.add(key)
        rec_warnings = list(rec.warnings)
        if rec.n is None and rec.k is None:
            rec_warnings.append("Missing n/k values; user must verify optical constants.")
        if rec.wavelength_min_nm is None or rec.wavelength_max_nm is None:
            rec_warnings.append("Missing wavelength range; user must verify validity band.")
        if rec.wavelength_min_nm is not None and rec.wavelength_max_nm is not None:
            if rec.wavelength_min_nm > rec.wavelength_max_nm:
                errors.append(f"Invalid wavelength range for {rec.name}.")
        normalized.append(rec.model_copy(update={"warnings": _unique(rec_warnings)}))
    if not normalized:
        errors.append("At least one user material record is required.")
    return UserMaterialValidationResult(
        valid=not errors,
        records=normalized,
        warnings=_unique(warnings),
        errors=errors,
    )


def merge_material_libraries(
    builtin_records: Iterable[Any],
    user_records: Iterable[UserMaterialRecord],
) -> MaterialLibraryMergeResult:
    builtin_list = [_builtin_to_dict(item) for item in builtin_records]
    user_list = list(user_records)
    builtin_names: dict[str, dict[str, Any]] = {}
    for item in builtin_list:
        for name in [item.get("material_id"), item.get("display_name"), *item.get("aliases", [])]:
            if name:
                builtin_names[_normalize(str(name))] = item

    conflicts: list[dict[str, Any]] = []
    warnings = [
        "Merged library is preview/design-assist only.",
        "User material records must be independently verified.",
    ]
    merged: list[dict[str, Any]] = []
    for item in builtin_list:
        record = dict(item)
        record.setdefault("source", "builtin")
        record.setdefault("user_must_verify", True)
        merged.append(record)

    for user in user_list:
        names = [user.name, *user.aliases]
        matched = [builtin_names[_normalize(name)] for name in names if _normalize(name) in builtin_names]
        if matched:
            conflicts.append(
                {
                    "user_material": user.name,
                    "matched_builtin": sorted({m.get("material_id", m.get("display_name")) for m in matched}),
                    "resolution": "kept_as_separate_user_candidate; builtin_not_overwritten",
                }
            )
        user_payload = user.model_dump()
        user_payload["source"] = user.provenance
        user_payload["preview_only"] = True
        user_payload["user_must_verify"] = True
        merged.append(user_payload)

    return MaterialLibraryMergeResult(
        builtin_count=len(builtin_list),
        user_count=len(user_list),
        merged_count=len(merged),
        conflicts=conflicts,
        warnings=warnings,
        records=merged,
    )


def _record_from_mapping(mapping: Any, *, provenance: Literal["user_uploaded", "user_pasted"]) -> UserMaterialRecord:
    if not isinstance(mapping, dict):
        raise ValueError("Each user material record must be an object.")
    aliases = mapping.get("aliases", [])
    if isinstance(aliases, str):
        aliases = [item.strip() for item in re.split(r"[;|,]", aliases) if item.strip()]
    return UserMaterialRecord(
        name=str(mapping.get("name") or mapping.get("material") or mapping.get("material_id") or "").strip(),
        aliases=list(aliases),
        wavelength_min_nm=_as_float(mapping.get("wavelength_min_nm") or mapping.get("min_nm")),
        wavelength_max_nm=_as_float(mapping.get("wavelength_max_nm") or mapping.get("max_nm")),
        n=_as_float(mapping.get("n")),
        k=_as_float(mapping.get("k")),
        source_note=mapping.get("source_note") or mapping.get("note"),
        provenance=provenance,
        user_must_verify=True,
        warnings=[],
    )


def _builtin_to_dict(item: Any) -> dict[str, Any]:
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if isinstance(item, dict):
        return dict(item)
    return {"display_name": str(item), "aliases": []}


def _as_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _find_float(text: str, pattern: str) -> float | None:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        return None
    return float(match.group(1))


def _normalize(value: str) -> str:
    return value.strip().lower().replace("-", "_").replace(" ", "_")


def _unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            result.append(value)
            seen.add(value)
    return result
