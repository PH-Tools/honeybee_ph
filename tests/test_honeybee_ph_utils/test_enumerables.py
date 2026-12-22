import pytest

import honeybee_energy_ph.load._ph_equip_types  # noqa: F401
import honeybee_ph.bldg_segment  # noqa: F401  (these imports define every enum)
import honeybee_ph.foundations  # noqa: F401
import honeybee_ph.phi  # noqa: F401
import honeybee_ph.phius  # noqa: F401
import honeybee_ph.properties.room  # noqa: F401
import honeybee_phhvac.hot_water_piping  # noqa: F401
import honeybee_phhvac.hot_water_piping_method  # noqa: F401
from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridgeType
from honeybee_ph_utils.aisi_s250_21 import StudSpacingInches
from honeybee_ph_utils.enumerables import CustomEnum, ValueNotAllowedError
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterTankType


class _OneBased(CustomEnum):
    allowed = ["1-A", "2-B", "3-C"]

    def __init__(self, _value=1):
        super(_OneBased, self).__init__(_value)


class _ZeroBased(CustomEnum):
    allowed = ["0-A", "1-B", "2-C"]

    def __init__(self, _value=0):
        super(_ZeroBased, self).__init__(_value, _index_offset=0)


@pytest.mark.parametrize("_in", [0, "0", -1, "-1", -2, -3, 4, False, True, 2.9, float("nan"), float("inf"), None, ""])
def test_one_based_rejects_numbers_outside_the_list(_in):
    with pytest.raises(ValueNotAllowedError):
        _OneBased(_in)


@pytest.mark.parametrize("_in", [-1, "-1", -2, -3, 3, False, True, 1.5])
def test_zero_based_rejects_numbers_outside_the_list(_in):
    with pytest.raises(ValueNotAllowedError):
        _ZeroBased(_in)


@pytest.mark.parametrize(
    "_in, _expected",
    [(1, "1-A"), (3, "3-C"), ("2", "2-B"), (" 2 ", "2-B"), (2.0, "2-B"), ("2-b", "2-B"), ("3-C", "3-C")],
)
def test_one_based_accepts_names_and_whole_numbers(_in, _expected):
    assert _OneBased(_in).value == _expected


@pytest.mark.parametrize("_in, _expected", [(0, "0-A"), ("0", "0-A"), (0.0, "0-A"), (2, "2-C")])
def test_zero_based_accepts_zero_and_whole_numbers(_in, _expected):
    assert _ZeroBased(_in).value == _expected


@pytest.mark.parametrize("_enum_type", [_OneBased, _ZeroBased])
def test_number_round_trips(_enum_type):
    for value in _enum_type.allowed:
        obj = _enum_type(value)
        assert _enum_type(obj.number).value == obj.value


def test_from_dict_default_is_first_option():
    assert _OneBased.from_dict({}).value == "1-A"


def test_name_match_wins_over_index():
    assert StudSpacingInches(16).value == "16"


def test_existing_offset_zero_enums_unchanged():
    assert PhThermalBridgeType(15).number == 15
    assert PhThermalBridgeType(15).value == "15-AMBIENT"
    assert PhHvacHotWaterTankType(0).value == "0-NO STORAGE TANK"
    with pytest.raises(ValueNotAllowedError):
        PhThermalBridgeType(-1)


class _WithPlaceholders(CustomEnum):
    allowed = ["1-A", "", "_", "4-D"]
    _placeholders = ("", "_")

    def __init__(self, _value=1):
        super(_WithPlaceholders, self).__init__(_value)


@pytest.mark.parametrize("invalid", [2, 3, "2", "3", " 2 ", 2.0, 3.0, "", "_"])
def test_placeholder_slots_rejected_on_init_and_mutation(invalid):
    with pytest.raises(ValueNotAllowedError) as exc_info:
        _WithPlaceholders(invalid)

    assert "Valid input: ['1-A', '4-D']" in str(exc_info.value)

    obj = _WithPlaceholders(4)
    with pytest.raises(ValueNotAllowedError) as exc_info:
        obj.value = invalid

    assert obj.value == "4-D"
    assert obj.number == 4
    assert "Valid input: ['1-A', '4-D']" in str(exc_info.value)


def test_valid_allowed_preserves_non_placeholder_enums():
    obj = _OneBased(1)
    assert obj.valid_allowed == ["1-A", "2-B", "3-C"]

    with pytest.raises(ValueNotAllowedError) as exc_info:
        _OneBased(99)

    assert "Valid input: ['1-A', '2-B', '3-C']" in str(exc_info.value)


def _shipped_enum_types(_cls=CustomEnum):
    for sub in _cls.__subclasses__():
        if sub.__module__ != __name__:
            yield sub
        for nested in _shipped_enum_types(sub):
            yield nested


def test_allowed_values_cannot_be_changed_through_an_instance():
    """Every shipped enum lists its allowed values in a tuple, so no instance can change them for all the others."""
    enum_types = [t for t in _shipped_enum_types() if t.__module__.startswith("honeybee_")]
    assert len(enum_types) >= 20
    assert [t.__name__ for t in enum_types if not isinstance(t.allowed, tuple)] == []
