from dataclasses import asdict, dataclass

import pytest

from honeybee_ph import site
from honeybee_ph_utils.read_only import ReadOnlyError, make_read_only


def test_basic_Climate_MonthlyValueSet():
    monthly_climate_collection = site.Climate_MonthlyValueSet()

    assert "january" in vars(monthly_climate_collection).keys()
    assert "july" in vars(monthly_climate_collection).keys()
    assert "december" in vars(monthly_climate_collection).keys()

    assert monthly_climate_collection


def test_set_Climate_MonthlyValueSet_values():
    monthly_climate_collection = site.Climate_MonthlyValueSet()

    monthly_climate_collection.values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    assert getattr(monthly_climate_collection, "january") == 1
    assert monthly_climate_collection.january == 1
    assert getattr(monthly_climate_collection, "july") == 7
    assert monthly_climate_collection.july == 7
    assert getattr(monthly_climate_collection, "december") == 12
    assert monthly_climate_collection.december == 12


def test_Climate_MonthlyValueSet_serialization_empty():
    monthly_climate_collection = site.Climate_MonthlyValueSet()
    d = monthly_climate_collection.to_dict()
    new_obj = site.Climate_MonthlyValueSet.from_dict(d)

    assert new_obj.to_dict() == d


def test_Climate_MonthlyValueSet_serialization_with_user_data():
    monthly_climate_collection = site.Climate_MonthlyValueSet()
    monthly_climate_collection.user_data["test_key"] = "test_value"
    d = monthly_climate_collection.to_dict()
    new_obj = site.Climate_MonthlyValueSet.from_dict(d)

    assert "test_key" in new_obj.user_data
    assert new_obj.to_dict() == d


def test_Climate_MonthlyValueSet_serialization_with_values():
    monthly_climate_collection = site.Climate_MonthlyValueSet()
    monthly_climate_collection.values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    d = monthly_climate_collection.to_dict()
    new_obj = site.Climate_MonthlyValueSet.from_dict(d)

    assert new_obj.to_dict() == d


def test_Climate_MonthlyValueSet_deserialization_when_identifier_is_missing():
    """when deserializing from dict, if identifier is missing, (old hbjson files))"""
    obj_1 = site.Climate_MonthlyValueSet()
    d1 = obj_1.to_dict()
    d1.pop("identifier", None)
    obj_2 = site.Climate_MonthlyValueSet.from_dict(d1)

    assert obj_2.identifier != obj_1.identifier
    assert isinstance(obj_2, site.Climate_MonthlyValueSet)
    assert obj_1.to_dict() != obj_2.to_dict()


def test_Climate_MonthlyValueSet_duplicate():
    monthly_climate_value_set = site.Climate_MonthlyValueSet()
    monthly_climate_value_set.user_data["test_key"] = "test_value"
    monthly_climate_value_set.values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    new_obj = monthly_climate_value_set.duplicate()

    assert new_obj.user_data == monthly_climate_value_set.user_data
    assert new_obj.to_dict() == monthly_climate_value_set.to_dict()
    assert new_obj.identifier == monthly_climate_value_set.identifier
    assert isinstance(new_obj, site.Climate_MonthlyValueSet)
    assert isinstance(new_obj, site._base._Base)
    assert "test_key" in new_obj.user_data

    assert new_obj.values == monthly_climate_value_set.values
    assert new_obj.january == monthly_climate_value_set.january
    assert new_obj.july == monthly_climate_value_set.july
    assert new_obj.december == monthly_climate_value_set.december


@pytest.mark.parametrize("read_only", [False, True])
def test_changing_one_item_of_the_values_is_refused(read_only):
    value_set = site.Climate_MonthlyValueSet([1.0] * 12)
    if read_only:
        make_read_only(value_set, "Duplicate it first.")

    with pytest.raises(ReadOnlyError, match="january"):
        value_set.values[0] = 5
    assert value_set.january == 1.0


def test_the_values_are_still_a_list_and_can_be_replaced_as_a_whole():
    value_set = site.Climate_MonthlyValueSet([1.0] * 12)
    assert value_set.values == [1.0] * 12

    value_set.values = [2.0] * 12
    value_set.march = 3.0
    assert value_set.values == [2.0, 2.0, 3.0] + [2.0] * 9


def test_the_month_names_cannot_be_changed():
    assert isinstance(site.Climate_MonthlyValueSet.months, tuple)


def test_a_dataclass_that_holds_the_values_can_still_be_converted_to_a_dict():
    """PHX keeps the values on its climate dataclass."""

    @dataclass
    class Climate:
        air: list

    assert asdict(Climate(site.Climate_MonthlyValueSet([1.0] * 12).values)) == {"air": [1.0] * 12}
