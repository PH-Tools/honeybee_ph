import pytest
from honeybee_energy.material.opaque import EnergyMaterialVegetation

from honeybee_energy_ph.properties.materials.opaque import EnergyMaterialVegetationPhProperties
from honeybee_ph_utils.color import PhColor


def test_energy_material_vegetation_ph_properties() -> None:
    new_prop = EnergyMaterialVegetationPhProperties(None)
    new_prop.id_num = 0
    assert new_prop.id_num == 0
    assert new_prop.ph_color is None

    # -- Test dict round trip
    d = new_prop.to_dict()
    new_prop = EnergyMaterialVegetationPhProperties.from_dict(d["ph"], None)
    assert new_prop.to_dict() == d
    assert new_prop.id_num == 0
    assert new_prop.ph_color is None


def test_energy_material_vegetation_ph_properties_with_color() -> None:
    new_prop = EnergyMaterialVegetationPhProperties(None)
    new_prop.id_num = 0
    new_prop.ph_color = PhColor.from_argb(255, 255, 255, 255)
    assert new_prop.id_num == 0
    assert new_prop.ph_color is not None
    assert new_prop.ph_color.a == 255
    assert new_prop.ph_color.r == 255
    assert new_prop.ph_color.g == 255
    assert new_prop.ph_color.b == 255

    # -- Test to dict
    d = new_prop.to_dict()
    new_prop = EnergyMaterialVegetationPhProperties.from_dict(d["ph"], None)
    assert new_prop.to_dict() == d
    assert new_prop.id_num == 0
    assert new_prop.ph_color is not None
    assert new_prop.ph_color.a == 255
    assert new_prop.ph_color.r == 255
    assert new_prop.ph_color.g == 255
    assert new_prop.ph_color.b == 255

    # -- Test copy
    new_prop_2 = new_prop.duplicate()
    assert new_prop_2.id_num == 0
    assert new_prop_2.ph_color is not None
    assert new_prop_2.ph_color.a == 255
    assert new_prop_2.ph_color.r == 255
    assert new_prop_2.ph_color.g == 255
    assert new_prop_2.ph_color.b == 255


def test_energy_material_vegetation_ph_properties_from_legacy_dict_without_divisions() -> None:
    # -- HBJSON written before 'divisions' was added (2025-02) has no such key
    legacy_dict = {"id_num": 3, "user_data": {"a": 1}}
    new_prop = EnergyMaterialVegetationPhProperties.from_dict(legacy_dict, None)
    assert new_prop.divisions is None
    assert new_prop.id_num == 3
    assert new_prop.to_dict() == {"ph": {"id_num": 3, "user_data": {"a": 1}, "divisions": None}}


def test_energy_material_vegetation_from_legacy_hbjson_without_divisions() -> None:
    mat_dict = EnergyMaterialVegetation("Legacy Vegetation").to_dict()
    del mat_dict["properties"]["ph"]["divisions"]
    mat_dict["properties"]["ph"]["id_num"] = 7

    new_mat = EnergyMaterialVegetation.from_dict(mat_dict)
    assert new_mat.properties.ph.id_num == 7
    assert new_mat.properties.ph.divisions is None


@pytest.mark.parametrize("bad_divisions", [{}, {"cells": []}, [], "bad", 1])
def test_energy_material_vegetation_ph_properties_from_dict_rejects_non_null_divisions(bad_divisions) -> None:
    with pytest.raises(ValueError):
        EnergyMaterialVegetationPhProperties.from_dict({"id_num": 0, "divisions": bad_divisions}, None)


def test_energy_material_vegetation_ph_properties_from_dict_copies_and_defaults_user_data() -> None:
    source = {"id_num": 0, "user_data": {"k": "v"}}
    prop = EnergyMaterialVegetationPhProperties.from_dict(source, None)
    source["user_data"]["k"] = "mutated"
    assert prop.user_data == {"k": "v"}

    assert EnergyMaterialVegetationPhProperties.from_dict({"id_num": 0, "user_data": None}, None).user_data == {}
