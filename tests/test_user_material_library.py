from optical_spec_agent.materials.catalog import list_materials
from optical_spec_agent.materials.user_library import (
    merge_material_libraries,
    parse_user_material_csv,
    parse_user_material_json,
    parse_user_material_text,
    validate_user_material_records,
)


def test_user_material_json_validates_and_requires_user_verification():
    records = parse_user_material_json(
        {
            "materials": [
                {
                    "name": "CustomGlass",
                    "aliases": ["CG"],
                    "wavelength_min_nm": 400,
                    "wavelength_max_nm": 700,
                    "n": 1.52,
                    "k": 0,
                }
            ]
        }
    )
    result = validate_user_material_records(records)

    assert result.valid is True
    assert result.records[0].user_must_verify is True
    assert result.records[0].provenance == "user_uploaded"


def test_user_material_csv_validates_with_warnings_for_missing_fields():
    records = parse_user_material_csv("name,aliases,n\nCustomFilm,film;cf,2.1\n")
    result = validate_user_material_records(records)

    assert result.valid is True
    assert result.records[0].name == "CustomFilm"
    assert any("wavelength range" in warning for warning in result.records[0].warnings)


def test_user_material_pasted_text_minimal_parse():
    records = parse_user_material_text("LabGlass n=1.51 k=0.0 450-700nm")
    result = validate_user_material_records(records)

    assert result.valid is True
    assert result.records[0].name == "LabGlass"
    assert result.records[0].wavelength_min_nm == 450
    assert result.records[0].user_must_verify is True


def test_user_material_merge_records_builtin_conflict_without_override():
    records = parse_user_material_json({"name": "SiO2", "aliases": ["silica"], "n": 1.47})
    validation = validate_user_material_records(records)
    merged = merge_material_libraries(list_materials(), validation.records)

    assert merged.user_count == 1
    assert merged.conflicts
    assert merged.conflicts[0]["resolution"] == "kept_as_separate_user_candidate; builtin_not_overwritten"
    user_items = [item for item in merged.records if item.get("source") == "user_uploaded"]
    assert user_items
    assert all(item.get("user_must_verify") is True for item in user_items)
    assert all(item.get("source") != "builtin" for item in user_items)
