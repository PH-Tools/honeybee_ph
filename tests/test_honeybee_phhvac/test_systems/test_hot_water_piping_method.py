import pytest

from honeybee_ph_utils.enumerables import ValueNotAllowedError
from honeybee_phhvac import hot_water_piping_method as hwpm
from honeybee_phhvac import hot_water_system as hws


@pytest.mark.parametrize(
    "make_method",
    [
        lambda: hwpm.PhHwPipingMethodIndividualPipes(12.5, 19.05),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator("6-PEX", 12.7, 3),
        lambda: hwpm.PhHwPipingMethodCalculator("floor", 3, 0.1234, False, 1),
    ],
)
def test_piping_method_round_trip_through_system(make_method):
    method = make_method()
    system = hws.PhHotWaterSystem()
    system.piping_method = method

    d = system.to_dict()
    new_system = hws.PhHotWaterSystem.from_dict(d)

    assert d["piping_method"]["type"] == method.__class__.__name__
    assert new_system.piping_method == method
    assert new_system.piping_method is not method
    assert new_system.piping_method.calc_method == method.calc_method
    assert new_system.to_dict() == d
    assert new_system == system


def test_system_without_piping_method_key_loads_as_none_and_writes_back_without_it():
    d = hws.PhHotWaterSystem().to_dict()
    assert "piping_method" not in d

    new_system = hws.PhHotWaterSystem.from_dict(d)

    assert new_system.piping_method is None
    assert "piping_method" not in new_system.to_dict()


def test_systems_differing_only_in_piping_method_are_not_equal():
    system_a = hws.PhHotWaterSystem()
    system_b = system_a.duplicate()
    assert system_a == system_b

    system_b.piping_method = hwpm.PhHwPipingMethodCalculator("unit")
    assert system_a != system_b

    system_a.piping_method = hwpm.PhHwPipingMethodCalculator("floor")
    assert system_a != system_b


def test_duplicate_copies_piping_method():
    system = hws.PhHotWaterSystem()
    system.piping_method = hwpm.PhHwPipingMethodSimplifiedCalculator()

    dup = system.duplicate()

    assert dup.piping_method == system.piping_method
    assert dup.piping_method is not system.piping_method


@pytest.mark.parametrize(
    "number, cls, basis",
    [
        (1, hwpm.PhHwPipingMethodIndividualPipes, None),
        (2, hwpm.PhHwPipingMethodSimplifiedCalculator, None),
        (3, hwpm.PhHwPipingMethodCalculator, "unit"),
        (4, hwpm.PhHwPipingMethodCalculator, "floor"),
    ],
)
def test_builder_from_calc_method(number, cls, basis):
    method = hwpm.PhHwPipingMethodBuilder.from_calc_method(number)

    assert isinstance(method, cls)
    assert method.calc_method == number
    if basis:
        assert method.basis == basis


@pytest.mark.parametrize("number", [0, 5, None, "x", 3.9, True])
def test_builder_rejects_unknown_calc_method(number):
    with pytest.raises(hwpm.UnknownPhHwPipingMethodError):
        hwpm.PhHwPipingMethodBuilder.from_calc_method(number)


def test_builder_rejects_unknown_type():
    with pytest.raises(hwpm.UnknownPhHwPipingMethodError):
        hwpm.PhHwPipingMethodBuilder.from_dict({"type": "NotAMethod"})


def test_default_objects_match_phx_defaults():
    individual = hwpm.PhHwPipingMethodIndividualPipes().to_dict()
    assert individual["length_m"] is None
    assert individual["pipe_diameter_mm"] is None

    simplified = hwpm.PhHwPipingMethodSimplifiedCalculator().to_dict()
    assert simplified["pipe_material"] == "2-COPPER_L"
    assert simplified["pipe_diameter_mm"] == 25.4
    assert simplified["num_bathrooms"] == 1

    calculator = hwpm.PhHwPipingMethodCalculator()
    assert calculator.calc_method == 3
    d = calculator.to_dict()
    assert d["fixture_effectiveness"] == "2-LOW_FLOW"
    assert d["fixture_effectiveness_value"] == 1.0
    assert d["all_pipes_insulated"] is True
    assert d["units_or_floors"] == "2-USER_DEFINED"


def test_calculator_rejects_bad_basis_and_effectiveness_value():
    with pytest.raises(ValueError):
        hwpm.PhHwPipingMethodCalculator("building")
    with pytest.raises(ValueError):
        hwpm.PhHwPipingMethodCalculator(_fixture_effectiveness_value=1.5)


def test_add_keeps_left_operand_piping_method():
    left = hws.PhHotWaterSystem()
    left.piping_method = hwpm.PhHwPipingMethodCalculator("unit")
    right = hws.PhHotWaterSystem()
    right.piping_method = hwpm.PhHwPipingMethodIndividualPipes()

    merged = left + right

    assert merged.piping_method == left.piping_method


def test_method_from_partial_or_null_dict_uses_defaults():
    method = hwpm.PhHwPipingMethodBuilder.from_dict(
        {"type": "PhHwPipingMethodCalculator", "fixture_effectiveness_value": None}
    )

    assert method == hwpm.PhHwPipingMethodCalculator()


def test_system_rejects_non_method_piping_method():
    system = hws.PhHotWaterSystem()
    with pytest.raises(TypeError):
        system.piping_method = 3


def test_calculator_non_default_values_serialize_as_given():
    method = hwpm.PhHwPipingMethodCalculator("floor", 3, 0.1234, False, 1)

    assert method.to_dict() == {
        "type": "PhHwPipingMethodCalculator",
        "basis": "floor",
        "fixture_effectiveness": "3-USER_DEFINED",
        "fixture_effectiveness_value": 0.1234,
        "all_pipes_insulated": False,
        "units_or_floors": "1-PH_CASE",
    }


@pytest.mark.parametrize(
    "build",
    [
        lambda: hwpm.PhHwPipingMethodCalculator(_fixture_effectiveness=0),
        lambda: hwpm.PhHwPipingMethodCalculator(_units_or_floors=-1),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator(_pipe_material=0),
        lambda: hwpm.PhHwPipingMethodCalculator(_all_pipes_insulated="no"),
        lambda: hwpm.PhHwPipingMethodIndividualPipes(float("nan")),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator(_pipe_diameter_mm=float("inf")),
        lambda: hwpm.PhHwPipingMethodCalculator(_fixture_effectiveness=2.9),
        lambda: hwpm.PhHwPipingMethodCalculator(_units_or_floors=True),
        lambda: hwpm.PhHwPipingMethodCalculator(_units_or_floors="0"),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator(_num_bathrooms=2.9),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator(_pipe_diameter_mm=-1),
        lambda: hwpm.PhHwPipingMethodIndividualPipes(_length_m=-1),
        lambda: hwpm.PhHwPipingMethodCalculator(_units_or_floors="+0"),
        lambda: hwpm.PhHwPipingMethodCalculator(_fixture_effectiveness="--1"),
        lambda: hwpm.PhHwPipingMethodSimplifiedCalculator(_num_bathrooms="1.00000000000000001"),
    ],
)
def test_methods_reject_invalid_inputs(build):
    with pytest.raises((ValueError, ValueNotAllowedError)):
        build()


def test_calculator_reads_string_false_as_false():
    method = hwpm.PhHwPipingMethodCalculator.from_dict(
        {"type": "PhHwPipingMethodCalculator", "all_pipes_insulated": "false"}
    )

    assert method.all_pipes_insulated is False


def test_individual_pipes_and_simplified_calculator_serialize_as_given():
    individual = hwpm.PhHwPipingMethodIndividualPipes(12.5, 19.05)
    simplified = hwpm.PhHwPipingMethodSimplifiedCalculator("6-PEX", 12.7, 0)

    assert individual.to_dict() == {
        "type": "PhHwPipingMethodIndividualPipes",
        "length_m": 12.5,
        "pipe_diameter_mm": 19.05,
    }
    assert simplified.to_dict() == {
        "type": "PhHwPipingMethodSimplifiedCalculator",
        "pipe_material": "6-PEX",
        "pipe_diameter_mm": 12.7,
        "num_bathrooms": 0,
    }


def test_assignment_after_construction_is_validated():
    method = hwpm.PhHwPipingMethodIndividualPipes()
    with pytest.raises(ValueError):
        method.length_m = float("nan")
    with pytest.raises(ValueError):
        hwpm.PhHwPipingMethodSimplifiedCalculator().num_bathrooms = 1.5


@pytest.mark.parametrize(
    "method",
    [
        hwpm.PhHwPipingMethodIndividualPipes(_pipe_diameter_mm=12.7),
        hwpm.PhHwPipingMethodSimplifiedCalculator(_pipe_diameter_mm=12.7),
    ],
    ids=["individual", "simplified"],
)
@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf")])
def test_diameter_assignment_is_validated_and_keeps_previous_value(method, bad):
    with pytest.raises(ValueError):
        method.pipe_diameter_mm = bad

    assert method.pipe_diameter_mm == 12.7


def test_enum_accepts_whole_number_codes_and_names():
    method = hwpm.PhHwPipingMethodCalculator(_fixture_effectiveness="3", _units_or_floors=1.0)

    assert method.fixture_effectiveness.value == "3-USER_DEFINED"
    assert method.units_or_floors.value == "1-PH_CASE"
    assert hwpm.PhHwPipingMethodSimplifiedCalculator("6-pex").pipe_material.value == "6-PEX"
