"""Local preview material catalog for optical design assistance."""

from .catalog import (
    diagnose_material_suitability,
    get_material,
    list_materials,
    search_materials,
    suggest_materials_for_application,
)
from .models import (
    MaterialDetail,
    MaterialSuitabilityDiagnostic,
    MaterialSummary,
    RefractiveIndexModel,
)
from .user_library import (
    MaterialLibraryMergeResult,
    UserMaterialRecord,
    UserMaterialValidationResult,
    merge_material_libraries,
    parse_user_material_csv,
    parse_user_material_json,
    parse_user_material_text,
    validate_user_material_records,
)

__all__ = [
    "MaterialLibraryMergeResult",
    "MaterialDetail",
    "MaterialSuitabilityDiagnostic",
    "MaterialSummary",
    "RefractiveIndexModel",
    "UserMaterialRecord",
    "UserMaterialValidationResult",
    "diagnose_material_suitability",
    "get_material",
    "list_materials",
    "merge_material_libraries",
    "parse_user_material_csv",
    "parse_user_material_json",
    "parse_user_material_text",
    "search_materials",
    "suggest_materials_for_application",
    "validate_user_material_records",
]
