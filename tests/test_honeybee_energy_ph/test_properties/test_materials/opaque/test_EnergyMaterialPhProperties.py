import pytest

from honeybee_energy_ph.properties.materials.opaque import EnergyMaterialPhProperties, PhDivisionGrid
from honeybee_ph_utils.color import PhColor


def test_energy_material_ph_properties_deprecated_properties() -> None:
    new_prop = EnergyMaterialPhProperties(None)
    with pytest.raises(DeprecationWarning):
        new_prop.percentage_of_assembly = 0.5

    with pytest.raises(DeprecationWarning):
        assert new_prop.percentage_of_assembly == 0.5

    with pytest.raises(DeprecationWarning):
        new_prop.base_materials = []

    with pytest.raises(DeprecationWarning):
        assert new_prop.base_materials == []

    with pytest.raises(DeprecationWarning):
        assert new_prop.add_base_material(None) == None

    with pytest.raises(DeprecationWarning):
        new_prop.clear_base_materials()


def test_energy_material_ph_properties_dict_round_trip() -> None:
    new_prop = EnergyMaterialPhProperties(None)
    new_prop.id_num = 0
    assert new_prop.id_num == 0
    assert new_prop.ph_color is None

    # -- Dict round trip
    d = new_prop.to_dict()
    new_prop = EnergyMaterialPhProperties.from_dict(d["ph"], None)
    assert new_prop.to_dict() == d
    assert new_prop.id_num == 0
    assert new_prop.ph_color is None


def test_energy_material_ph_properties_duplicate():
    new_prop = EnergyMaterialPhProperties(None)
    new_prop.id_num = 0
    new_prop_2 = new_prop.duplicate()
    assert new_prop_2.id_num == 0
    assert new_prop_2.ph_color is None


def test_energy_material_ph_properties_with_color() -> None:
    new_prop = EnergyMaterialPhProperties(None)
    new_prop.id_num = 0
    new_prop.ph_color = PhColor.from_argb(255, 255, 255, 255)
    assert new_prop.id_num == 0
    assert new_prop.ph_color.a == 255
    assert new_prop.ph_color.r == 255
    assert new_prop.ph_color.g == 255
    assert new_prop.ph_color.b == 255

    # -- Test dict round trip
    d = new_prop.to_dict()
    new_prop = EnergyMaterialPhProperties.from_dict(d["ph"], None)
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


def test_energy_material_ph_properties_str_and_repr() -> None:
    prop = EnergyMaterialPhProperties(None)
    prop.id_num = 5
    expected = "EnergyMaterialPhProperties(id_num=5, ph_color=None)"
    assert str(prop) == expected
    assert repr(prop) == expected
    assert prop.ToString() == expected


@pytest.mark.parametrize(
    "legacy_dict",
    [
        {"id_num": 3, "user_data": {"a": 1}},
        {"id_num": 3, "user_data": {"a": 1}, "divisions": None},
    ],
)
def test_energy_material_ph_properties_from_dict_missing_or_none_divisions(legacy_dict) -> None:
    prop = EnergyMaterialPhProperties.from_dict(legacy_dict, None)
    assert isinstance(prop.divisions, PhDivisionGrid)
    assert prop.divisions.column_count == 0
    assert prop.divisions.row_count == 0
    assert prop.divisions.cells == []
    d = prop.to_dict()
    assert EnergyMaterialPhProperties.from_dict(d["ph"], None).to_dict() == d


def test_ph_division_grid_from_dict_none_returns_empty_grid() -> None:
    grid = PhDivisionGrid.from_dict(None)
    assert grid.column_count == 0
    assert grid.row_count == 0
    assert grid.cells == []


@pytest.mark.parametrize("bad_divisions", [[], 0, False, "bad"])
def test_energy_material_ph_properties_from_dict_malformed_divisions_raises(bad_divisions) -> None:
    with pytest.raises(ValueError):
        EnergyMaterialPhProperties.from_dict({"id_num": 0, "divisions": bad_divisions}, None)


def test_energy_material_ph_properties_from_dict_copies_and_defaults_user_data() -> None:
    source = {"id_num": 0, "user_data": {"k": "v"}}
    prop = EnergyMaterialPhProperties.from_dict(source, None)
    source["user_data"]["k"] = "mutated"
    assert prop.user_data == {"k": "v"}

    assert EnergyMaterialPhProperties.from_dict({"id_num": 0, "user_data": None}, None).user_data == {}
