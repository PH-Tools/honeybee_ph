from copy import copy

import pytest

from honeybee_ph_standards.sourcefactors import factors


def test_clean_input() -> None:
    assert factors.clean_input(None) == None
    assert factors.clean_input("") == ""
    assert factors.clean_input("abc") == "ABC"
    assert factors.clean_input("abc ") == "ABC"
    assert factors.clean_input(" abc") == "ABC"
    assert factors.clean_input(" abc ") == "ABC"
    assert factors.clean_input(" abc def ") == "ABC_DEF"


def test_Factor() -> None:
    factor = factors.Factor()
    assert factor.fuel_name == ""
    assert factor.value == 0.0
    assert factor.unit == ""
    d = factor.to_dict()
    assert d == {"fuel_name": "", "value": 0.0, "units": ""}
    assert factors.Factor.from_dict(d).to_dict() == d


def test_FactorCollection() -> None:
    factor_collection = factors.FactorCollection()
    factor_collection.add_factor(factors.Factor("abc", 1.0, "KWH/KWH"))
    assert len(factor_collection.factors) == 1

    d = factor_collection.to_dict()
    assert d == {"factors": [{"fuel_name": "ABC", "value": 1.0, "units": "KWH/KWH"}]}
    assert factors.FactorCollection.from_dict(d).to_dict() == d


def test_FactorCollection_from_dict_missing_or_none_factors() -> None:
    for raw in ({}, {"factors": None}):
        fc = factors.FactorCollection.from_dict(raw)
        assert fc.factors == []
        assert fc.to_dict() == {"factors": []}


def test_FactorCollection_get_nonexisting_factor():
    factor_collection = factors.FactorCollection()

    with pytest.raises(ValueError):
        factor_collection.get_factor("abc")


def test_FactorCollection_get_existing_factor():
    factor_collection = factors.FactorCollection()
    factor_collection.add_factor(factors.Factor("abc", 1.0, "KWH/KWH"))
    factor = factor_collection.get_factor("ABC")
    assert factor.value == 1.0
    assert factor.unit == "KWH/KWH"


def test_Factor_duplicate_and_copy() -> None:
    factor = factors.Factor("natural_gas", 1.1, "KWH/KWH")
    # Preserve raw casing (as set by build_factors_from_library / from_dict) without re-cleaning
    factor.unit = "kWh/kWh"
    factor.display_name = "Gas_Factor"
    factor.user_data["source"] = "original"

    for dup in (factor.duplicate(), copy(factor)):
        assert dup is not factor
        assert dup.identifier == factor.identifier
        assert dup.display_name == factor.display_name
        assert dup.fuel_name == "NATURAL_GAS"
        assert dup.value == 1.1
        assert dup.unit == "kWh/kWh"
        assert dup.user_data == {"source": "original"}
        assert dup.user_data is not factor.user_data

        dup.fuel_name = "ELECTRICITY"
        dup.value = 3.0
        dup.unit = "G/KWH"
        dup.user_data["source"] = "mutated"
        dup.user_data["extra"] = True

        assert factor.fuel_name == "NATURAL_GAS"
        assert factor.value == 1.1
        assert factor.unit == "kWh/kWh"
        assert factor.user_data == {"source": "original"}


def test_FactorCollection_duplicate_isolates_factors_and_user_data() -> None:
    fc = factors.FactorCollection("Source_Energy")
    fc.user_data["origin"] = "original"
    f1 = factors.Factor("ELECTRICITY", 2.8, "KWH/KWH")
    f2 = factors.Factor("NATURAL_GAS", 1.1, "KWH/KWH")
    fc.add_factor(f1)
    fc.add_factor(f2)

    dup = fc.duplicate()

    assert dup is not fc
    assert dup.identifier == fc.identifier
    assert dup.name == fc.name
    assert dup.user_data == {"origin": "original"}
    assert dup.user_data is not fc.user_data
    assert len(dup.factors) == 2
    assert dup.factors[0] is not f1
    assert dup.factors[1] is not f2
    assert dup.factors[0].identifier == f1.identifier
    assert dup.factors[1].identifier == f2.identifier

    dup.factors[0].value = 3.5
    dup.factors[0].user_data["k"] = "v"
    dup.user_data["origin"] = "mutated"

    assert f1.value == 2.8
    assert f1.user_data == {}
    assert fc.user_data == {"origin": "original"}


@pytest.mark.parametrize("cls", [factors.Factor, factors.FactorCollection])
def test_factor_classes_from_dict_handle_none_empty_and_isolated_base_attrs(cls) -> None:
    source_dict = cls().to_dict()
    source_dict["identifier"] = None
    source_dict["display_name"] = None
    source_dict["user_data"] = None

    restored_none = cls.from_dict(source_dict)
    assert restored_none.identifier
    assert restored_none.identifier != "None"
    assert restored_none.display_name == restored_none.identifier
    assert restored_none.user_data == {}

    source_dict["identifier"] = "explicit-factor-id"
    source_dict["display_name"] = ""
    source_dict["user_data"] = {"k": "v"}

    restored = cls.from_dict(source_dict)
    source_dict["user_data"]["k"] = "mutated"

    assert restored.identifier == "explicit-factor-id"
    assert restored.display_name == ""
    assert restored.user_data == {"k": "v"}
