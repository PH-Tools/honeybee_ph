from copy import copy

from honeybee_phhvac import ventilation


def test_default_ventilator():
    o1 = ventilation.Ventilator()
    assert o1.ToString()

    d = o1.to_dict()
    o2 = ventilation.Ventilator.from_dict(d)
    assert o2.to_dict() == o1.to_dict()


def test_dict_round_trip_default_ventilator():
    o1 = ventilation.Ventilator()
    d1 = o1.to_dict()
    assert "subsoil_heat_exchange_efficiency" not in d1
    assert "preheated_intake_temperature_c" not in d1

    o2 = ventilation.Ventilator.from_dict(d1)

    assert o1.to_dict() == o2.to_dict()

    # -- user_data
    o2.user_data["test_key"] = "test_value"
    d2 = o2.to_dict()
    o3 = ventilation.Ventilator.from_dict(d2)
    assert o2.to_dict() == o3.to_dict()


def test_duplicate_default_ventilator():
    o1 = ventilation.Ventilator()
    assert o1.ToString()

    o2 = o1.duplicate()
    assert o2.to_dict() == o1.to_dict()

    # -- user_data
    o2.user_data["test_key"] = "test_value"
    assert "test_key" not in o1.user_data
    assert "test_key" in o2.user_data


def test_copy_default_ventilator():
    o1 = ventilation.Ventilator()
    assert o1.ToString()

    o2 = copy(o1)
    assert o2.to_dict() == o1.to_dict()

    # -- user_data
    o2.user_data["test_key"] = "test_value"
    assert "test_key" not in o1.user_data
    assert "test_key" in o2.user_data


def test_sort_ventilators_by_identifier():
    o1 = ventilation.Ventilator()
    o1.identifier = 1

    o2 = ventilation.Ventilator()
    o2.identifier = 2

    assert o1 < o2


def test_custom_ventilator():
    o1 = ventilation.Ventilator()
    o1.display_name = "Another"
    o1.id_num = 12
    o1.quantity = 2
    o1.sensible_heat_recovery = 0.74
    o1.latent_heat_recovery = 0.67
    o1.electric_efficiency = 0.6788
    o1.frost_protection_reqd = False
    o1.temperature_below_defrost_used = -12
    o1.in_conditioned_space = False
    o1.subsoil_heat_exchange_efficiency = 0.3
    o1.preheated_intake_temperature_c = 8.0

    assert o1.ToString()

    d = o1.to_dict()
    o2 = ventilation.Ventilator.from_dict(d)
    assert o2.to_dict() == o1.to_dict()


def test_default_ventilator_from_legacy_dict():
    o1 = ventilation.Ventilator()
    d1 = o1.to_dict()

    o2 = ventilation.Ventilator.from_dict(d1)
    assert o2.subsoil_heat_exchange_efficiency is None
    assert o2.preheated_intake_temperature_c is None
    assert o2.to_dict() == d1


def test_subsoil_heat_exchange_round_trip():
    o1 = ventilation.Ventilator()
    o1.subsoil_heat_exchange_efficiency = 0.3
    o1.preheated_intake_temperature_c = 8.0

    o2 = o1.duplicate()
    assert o2.subsoil_heat_exchange_efficiency == 0.3
    assert o2.preheated_intake_temperature_c == 8.0

    d1 = o2.to_dict()
    assert d1["subsoil_heat_exchange_efficiency"] == 0.3
    assert d1["preheated_intake_temperature_c"] == 8.0

    o3 = ventilation.Ventilator.from_dict(d1)
    assert o3.subsoil_heat_exchange_efficiency == 0.3
    assert o3.preheated_intake_temperature_c == 8.0
    assert o3.to_dict() == d1


def test_zero_subsoil_heat_exchange_efficiency_is_serialized():
    o1 = ventilation.Ventilator()
    o1.subsoil_heat_exchange_efficiency = 0.0

    d1 = o1.to_dict()
    assert "subsoil_heat_exchange_efficiency" in d1
    assert d1["subsoil_heat_exchange_efficiency"] == 0.0
    assert "preheated_intake_temperature_c" not in d1

    o2 = ventilation.Ventilator.from_dict(d1)
    assert o2.subsoil_heat_exchange_efficiency == 0.0
    assert o2.preheated_intake_temperature_c is None


# -----------------------------------------------------------------------------
# -- Summer bypass


def test_ventilator_has_summer_bypass_by_default():
    o1 = ventilation.Ventilator()

    assert o1.has_summer_bypass is True
    assert o1.to_dict()["has_summer_bypass"] is True


def test_ventilator_without_summer_bypass_dict_roundtrip():
    o1 = ventilation.Ventilator()
    o1.has_summer_bypass = False

    d1 = o1.to_dict()
    o2 = ventilation.Ventilator.from_dict(d1)

    assert d1["has_summer_bypass"] is False
    assert o2.has_summer_bypass is False
    assert o2.to_dict() == d1


def test_ventilator_from_dict_written_before_has_summer_bypass():
    d1 = ventilation.Ventilator().to_dict()
    d1.pop("has_summer_bypass", None)

    o1 = ventilation.Ventilator.from_dict(d1)

    assert o1.has_summer_bypass is True


def test_ventilator_without_summer_bypass_duplicate():
    o1 = ventilation.Ventilator()
    o1.has_summer_bypass = False

    assert o1.duplicate().has_summer_bypass is False
    assert copy(o1).has_summer_bypass is False
