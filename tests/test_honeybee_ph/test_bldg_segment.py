import warnings

import pytest
from ladybug_geometry.geometry3d import LineSegment3D, Point3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import (
    BldgSegment,
    PhSummerVentilationExtractSystemControl,
    PhVentilationSummerBypassMode,
    PhWindExposureType,
    SegmentThermalBridgesRemovedError,
    SetPoints,
    SummerVentilation,
)
from honeybee_ph_standards.sourcefactors.factors import Factor

# -- SetPoints -----------------------------------------------------------------


def test_set_points_round_trip():
    # -- default attrs
    o1 = SetPoints()
    d1 = o1.to_dict()
    o2 = SetPoints.from_dict(d1)

    assert o2.to_dict() == d1

    # -- customize attrs
    o1.winter = 22.3
    o1.summer = 134.8
    o1.mechanical_cooling = True
    d3 = o1.to_dict()
    o3 = SetPoints.from_dict(d3)

    assert o3.to_dict() == d3


def test_set_points_duplicate():
    o1 = SetPoints()
    o2 = o1.duplicate()

    assert o1.to_dict() == o2.to_dict()


def test_set_points_duplicate_isolates_user_data():
    o1 = SetPoints()
    o1.user_data["note"] = "original"

    o2 = o1.duplicate()

    assert o2 is not o1
    assert o2.user_data == {"note": "original"}
    assert o2.user_data is not o1.user_data

    o2.user_data["note"] = "mutated"
    o2.user_data["extra"] = 1
    assert o1.user_data == {"note": "original"}


def test_set_points_mechanical_cooling_default_and_legacy_default():
    o1 = SetPoints()
    assert o1.mechanical_cooling is False

    legacy_dict = o1.to_dict()
    del legacy_dict["mechanical_cooling"]
    o2 = SetPoints.from_dict(legacy_dict)

    assert o2.mechanical_cooling is False


def test_set_points_equality_includes_mechanical_cooling():
    o1 = SetPoints()
    o2 = o1.duplicate()
    assert o1 == o2
    # -- '__ne__' is explicit for IronPython-2.7, so check it directly
    assert not (o1 != o2)

    o2.mechanical_cooling = True
    assert o1 != o2
    assert not (o1 == o2)


def test_set_points_hash_matches_equality_values():
    o1 = SetPoints()
    o2 = o1.duplicate()
    assert o1 == o2
    assert hash(o1) == hash(o2)

    o3 = SetPoints()
    o3.winter = 18.0
    assert o1 != o3
    assert hash(o1) != hash(o3)


# -- SummerVentilation ---------------------------------------------------------


def test_summer_ventilation_default():
    sv = SummerVentilation()
    assert sv.summer_bypass_mode.value == "4-ALWAYS"
    assert sv.ventilation_system_ach is None
    assert sv.daytime_extract_system_ach == 0.0
    assert sv.daytime_extract_system_fan_power_wh_m3 == 0.0
    assert sv.daytime_window_ach == 0.0
    assert sv.nighttime_extract_system_ach == 0.0
    assert sv.nighttime_extract_system_fan_power_wh_m3 == 0.0
    assert sv.nighttime_extract_system_heat_fraction == 0.0
    assert sv.nighttime_extract_system_control.value == "1-TEMPERATURE_CONTROLLED"
    assert sv.nighttime_window_ach == 0.0
    assert sv.nighttime_minimum_indoor_temp_C == 0.0


def test_summer_ventilation_init_with_args():
    sv = SummerVentilation(
        _ventilation_system_ach=1.5,
        _ventilation_system_summer_bypass_mode=2,
        _daytime_extract_system_ach=0.3,
        _daytime_extract_system_fan_power_wh_m3=0.45,
        _daytime_window_ach=0.5,
        _nighttime_extract_system_ach=0.6,
        _nighttime_extract_system_fan_power_wh_m3=0.55,
        _nighttime_extract_system_heat_fraction=0.7,
        _nighttime_extract_system_control="2-HUMIDITY_CONTROLLED",
        _nighttime_window_ach=0.9,
        _nighttime_minimum_indoor_temp_C=18.0,
    )
    assert sv.ventilation_system_ach == 1.5
    assert sv.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"
    assert sv.daytime_extract_system_ach == 0.3
    assert sv.daytime_extract_system_fan_power_wh_m3 == 0.45
    assert sv.daytime_window_ach == 0.5
    assert sv.nighttime_extract_system_ach == 0.6
    assert sv.nighttime_extract_system_fan_power_wh_m3 == 0.55
    assert sv.nighttime_extract_system_heat_fraction == 0.7
    assert sv.nighttime_extract_system_control.value == "2-HUMIDITY_CONTROLLED"
    assert sv.nighttime_window_ach == 0.9
    assert sv.nighttime_minimum_indoor_temp_C == 18.0


def test_summer_ventilation_round_trip():
    sv1 = SummerVentilation()
    d1 = sv1.to_dict()
    sv2 = SummerVentilation.from_dict(d1)

    assert sv2.to_dict() == d1
    assert sv2.summer_bypass_mode.value == sv1.summer_bypass_mode.value


def test_summer_ventilation_round_trip_custom():
    sv1 = SummerVentilation()
    sv1.summer_bypass_mode = PhVentilationSummerBypassMode(2)
    sv1.ventilation_system_ach = 2.5
    sv1.daytime_extract_system_ach = 0.4
    sv1.daytime_extract_system_fan_power_wh_m3 = 0.55
    sv1.daytime_window_ach = 0.6
    sv1.nighttime_extract_system_ach = 0.7
    sv1.nighttime_extract_system_fan_power_wh_m3 = 0.65
    sv1.nighttime_extract_system_heat_fraction = 0.8
    sv1.nighttime_extract_system_control = PhSummerVentilationExtractSystemControl("2-HUMIDITY_CONTROLLED")
    sv1.nighttime_window_ach = 1.0
    sv1.nighttime_minimum_indoor_temp_C = 16.0

    d1 = sv1.to_dict()
    sv2 = SummerVentilation.from_dict(d1)

    assert sv2.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"
    assert sv2.ventilation_system_ach == 2.5
    assert sv2.daytime_extract_system_ach == 0.4
    assert sv2.daytime_extract_system_fan_power_wh_m3 == 0.55
    assert sv2.daytime_window_ach == 0.6
    assert sv2.nighttime_extract_system_ach == 0.7
    assert sv2.nighttime_extract_system_fan_power_wh_m3 == 0.65
    assert sv2.nighttime_extract_system_heat_fraction == 0.8
    assert sv2.nighttime_extract_system_control.value == "2-HUMIDITY_CONTROLLED"
    assert sv2.nighttime_window_ach == 1.0
    assert sv2.nighttime_minimum_indoor_temp_C == 16.0
    assert sv2.to_dict() == d1


def test_summer_ventilation_duplicate():
    sv1 = SummerVentilation()
    sv1.summer_bypass_mode = PhVentilationSummerBypassMode(3)
    sv1.ventilation_system_ach = 1.2
    sv1.daytime_extract_system_ach = 0.3
    sv1.daytime_extract_system_fan_power_wh_m3 = 0.4
    sv1.daytime_window_ach = 0.5
    sv1.nighttime_extract_system_ach = 0.6
    sv1.nighttime_extract_system_fan_power_wh_m3 = 0.7
    sv1.nighttime_extract_system_heat_fraction = 0.8
    sv1.nighttime_extract_system_control = PhSummerVentilationExtractSystemControl("2-HUMIDITY_CONTROLLED")
    sv1.nighttime_window_ach = 1.0
    sv1.nighttime_minimum_indoor_temp_C = 15.0

    sv2 = sv1.duplicate()

    assert sv2.summer_bypass_mode.value == sv1.summer_bypass_mode.value
    assert sv2.ventilation_system_ach == sv1.ventilation_system_ach
    assert sv2.nighttime_minimum_indoor_temp_C == sv1.nighttime_minimum_indoor_temp_C
    assert sv2.to_dict() == sv1.to_dict()
    # Verify it's a true copy, not a reference
    assert sv2 is not sv1
    assert sv2.summer_bypass_mode is not sv1.summer_bypass_mode


def test_summer_ventilation_duplicate_isolates_user_data():
    sv1 = SummerVentilation()
    sv1.user_data["note"] = "original"

    sv2 = sv1.duplicate()

    assert sv2 is not sv1
    assert sv2.user_data == {"note": "original"}
    assert sv2.user_data is not sv1.user_data

    sv2.user_data["note"] = "mutated"
    sv2.user_data["extra"] = 1
    assert sv1.user_data == {"note": "original"}


# -- BldgSegment ---------------------------------------------------------------


def test_default_bdg_segment_round_trip():
    o1 = BldgSegment()
    d1 = o1.to_dict()
    o2 = BldgSegment.from_dict(d1)

    assert o2.to_dict() == o1.to_dict()


def test_bdg_segment_thermal_bridge_api_raises_with_replacement():
    o1 = BldgSegment()
    tb_geom = LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(10, 0, 0))
    tb1 = PhThermalBridge(_identifier="test", _geometry=tb_geom)

    with pytest.raises(SegmentThermalBridgesRemovedError, match="room.properties.ph.thermal_bridges"):
        o1.add_new_thermal_bridge(tb1)
    with pytest.raises(SegmentThermalBridgesRemovedError, match="with_added"):
        o1.thermal_bridges
    with pytest.raises(SegmentThermalBridgesRemovedError):
        o1.thermal_bridges = {}
    # -- Not an AttributeError: CPython's hasattr() must not report a segment without runs.
    with pytest.raises(SegmentThermalBridgesRemovedError):
        hasattr(o1, "thermal_bridges")


def test_bdg_segment_ignores_v1_thermal_bridges_and_stops_writing_them():
    tb_geom = LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(10, 0, 0))
    v1 = BldgSegment().to_dict()
    v1["thermal_bridges"] = {"test": PhThermalBridge(_identifier="test", _geometry=tb_geom).to_dict()}

    o2 = BldgSegment.from_dict(v1)

    assert "thermal_bridges" not in o2.to_dict()


def test_bdg_segment_round_trip_w_user_data():
    o1 = BldgSegment()

    # -- Add user-data
    o1.user_data["test_key"] = "test_value"

    d1 = o1.to_dict()
    o2 = BldgSegment.from_dict(d1)

    assert "test_key" in o2.user_data
    assert o2.to_dict() == o1.to_dict()


def test_default_bdg_segment_duplicate():
    o1 = BldgSegment()
    o2 = o1.duplicate()

    assert o1.to_dict() == o2.to_dict()


def test_bdg_segment_w_user_data_duplicate():
    o1 = BldgSegment()

    # -- Add a new TB
    o1.user_data["test_key"] = "test_value"

    o2 = o1.duplicate()

    assert "test_key" in o2.user_data
    assert o1.to_dict() == o2.to_dict()


def test_bldg_segment_duplicate_isolates_factors_and_child_user_data():
    seg1 = BldgSegment()
    seg1.source_energy_factors.add_factor(Factor("ELECTRICITY", 2.8, "KWH/KWH"))
    seg1.co2e_factors.add_factor(Factor("ELECTRICITY", 400.0, "G/KWH"))
    seg1.summer_ventilation.user_data["sv_key"] = "original"
    seg1.set_points.user_data["sp_key"] = "original"

    seg2 = seg1.duplicate()

    seg2.source_energy_factors.factors[0].value = 3.0
    seg2.co2e_factors.factors[0].value = 150.0
    seg2.summer_ventilation.user_data["sv_key"] = "mutated"
    seg2.set_points.user_data["sp_key"] = "mutated"

    assert seg1.source_energy_factors.factors[0].value == 2.8
    assert seg1.co2e_factors.factors[0].value == 400.0
    assert seg1.summer_ventilation.user_data == {"sv_key": "original"}
    assert seg1.set_points.user_data == {"sp_key": "original"}


# -- Deprecated summer_hrv_bypass_mode property --------------------------------


def test_deprecated_summer_hrv_bypass_mode_getter():
    seg = BldgSegment()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        _ = seg.summer_hrv_bypass_mode
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
        assert "summer_ventilation" in str(w[0].message)


def test_deprecated_summer_hrv_bypass_mode_setter():
    seg = BldgSegment()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        seg.summer_hrv_bypass_mode = PhVentilationSummerBypassMode(2)
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
    # Verify value was set through to the underlying object
    assert seg.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"


def test_deprecated_summer_hrv_bypass_mode_setter_with_int():
    seg = BldgSegment()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        seg.summer_hrv_bypass_mode = 3
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
    assert seg.summer_ventilation.summer_bypass_mode.value == "3-ENTHALPY CONTROLLED"


def test_deprecated_summer_hrv_bypass_mode_setter_with_string():
    seg = BldgSegment()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        seg.summer_hrv_bypass_mode = "2-Temperature Controlled"
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
    assert seg.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"


def test_set_summer_bypass_mode_roundtrip_via_deprecated():
    """Round-trip through the deprecated property still works."""
    seg1 = BldgSegment()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        seg1.summer_hrv_bypass_mode = PhVentilationSummerBypassMode(2)

    d1 = seg1.to_dict()
    seg2 = BldgSegment.from_dict(d1)

    assert seg2.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"


def test_set_summer_bypass_mode_roundtrip_via_new_api():
    """Round-trip through the new summer_ventilation API."""
    seg1 = BldgSegment()
    seg1.summer_ventilation.summer_bypass_mode = PhVentilationSummerBypassMode(2)

    d1 = seg1.to_dict()
    seg2 = BldgSegment.from_dict(d1)

    assert seg2.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"
    assert seg2.to_dict() == d1


def test_set_summer_bypass_mode_duplicate_via_deprecated():
    seg1 = BldgSegment()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        seg1.summer_hrv_bypass_mode = PhVentilationSummerBypassMode(2)

    seg2 = seg1.duplicate()

    assert seg2.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"
    assert seg2.to_dict() == seg1.to_dict()


# -- Old serialization format backwards compat ---------------------------------


def test_from_dict_with_old_format():
    """Old JSON files have 'summer_hrv_bypass_mode' at the top level, not 'summer_ventilation'."""
    seg1 = BldgSegment()
    d1 = seg1.to_dict()

    # Simulate an old-format dict: replace 'summer_ventilation' with flat 'summer_hrv_bypass_mode'
    summer_vent_dict = d1.pop("summer_ventilation")
    d1["summer_hrv_bypass_mode"] = summer_vent_dict["summer_bypass_mode"]

    seg2 = BldgSegment.from_dict(d1)

    # The bypass mode value should survive the old-format round-trip
    assert seg2.summer_ventilation.summer_bypass_mode.value == "4-ALWAYS"


def test_from_dict_with_old_format_custom_value():
    """Old JSON with a non-default bypass mode deserializes correctly."""
    seg1 = BldgSegment()
    d1 = seg1.to_dict()

    # Simulate old format with custom value
    d1.pop("summer_ventilation")
    d1["summer_hrv_bypass_mode"] = {"value": "2-TEMPERATURE CONTROLLED"}

    seg2 = BldgSegment.from_dict(d1)

    assert seg2.summer_ventilation.summer_bypass_mode.value == "2-TEMPERATURE CONTROLLED"


def test_from_dict_new_format_takes_precedence():
    """If both keys exist (shouldn't happen normally), new format wins."""
    seg1 = BldgSegment()
    d1 = seg1.to_dict()

    # Add an old key alongside the new one — new key should win
    d1["summer_hrv_bypass_mode"] = {"value": "1-NONE"}

    seg2 = BldgSegment.from_dict(d1)

    # New format (4-ALWAYS default) takes precedence over old key (1-NONE)
    assert seg2.summer_ventilation.summer_bypass_mode.value == "4-ALWAYS"


def test_to_dict_uses_new_format():
    """to_dict should serialize under 'summer_ventilation', not 'summer_hrv_bypass_mode'."""
    seg = BldgSegment()
    d = seg.to_dict()

    assert "summer_ventilation" in d
    assert "summer_hrv_bypass_mode" not in d
    sv_dict = d["summer_ventilation"]
    assert "summer_bypass_mode" in sv_dict
    assert "ventilation_system_ach" in sv_dict
    assert "daytime_extract_system_ach" in sv_dict
    assert "daytime_extract_system_fan_power_wh_m3" in sv_dict
    assert "daytime_window_ach" in sv_dict
    assert "nighttime_extract_system_ach" in sv_dict
    assert "nighttime_extract_system_fan_power_wh_m3" in sv_dict
    assert "nighttime_extract_system_heat_fraction" in sv_dict
    assert "nighttime_extract_system_control" in sv_dict
    assert "nighttime_window_ach" in sv_dict
    assert "nighttime_minimum_indoor_temp_C" in sv_dict


def test_default_summer_bypass_mode_preserved():
    """The default bypass mode should be '4-Always' to match the old behavior."""
    seg = BldgSegment()
    assert seg.summer_ventilation.summer_bypass_mode.value == "4-ALWAYS"


# -- Wind exposure type --------------------------------------------------------


def test_set_wind_exposure_type_roundtrip():
    seg1 = BldgSegment()
    seg1.wind_exposure_type = PhWindExposureType(2)

    d1 = seg1.to_dict()
    seg2 = BldgSegment.from_dict(d1)
    assert seg2.wind_exposure_type.number == 2
    assert seg2.wind_exposure_type == seg1.wind_exposure_type


def test_set_wind_exposure_type_duplicate():
    seg1 = BldgSegment()
    seg1.wind_exposure_type = PhWindExposureType(2)

    seg2 = seg1.duplicate()
    assert seg2.wind_exposure_type.number == 2
    assert seg2.wind_exposure_type == seg1.wind_exposure_type


def test_bldg_segment_from_dict_without_mech_room_temp():
    # -- 'mech_room_temp' was added in v1.9.0; older HBJSON lacks it
    d = BldgSegment().to_dict()
    del d["mech_room_temp"]
    assert BldgSegment.from_dict(d).mech_room_temp == 20.0


def test_bldg_segment_from_dict_ignores_legacy_average_occupants():
    # -- 'average_occupants' was briefly emitted in v1.33.89 and reverted in v1.33.90
    for legacy_value in (6.7, None):
        d = BldgSegment().to_dict()
        assert "average_occupants" not in d
        d["average_occupants"] = legacy_value
        seg = BldgSegment.from_dict(d)
        assert not hasattr(seg, "average_occupants")
        assert "average_occupants" not in seg.to_dict()


# -- Certification scope -------------------------------------------------------


def test_bldg_segment_is_certified_default_and_legacy_missing():
    seg = BldgSegment()
    assert seg.is_certified is True

    legacy_dict = seg.to_dict()
    assert "is_certified" in legacy_dict
    assert legacy_dict["is_certified"] is True
    del legacy_dict["is_certified"]

    restored = BldgSegment.from_dict(legacy_dict)
    assert restored.is_certified is True


def test_bldg_segment_is_certified_legacy_none_resolves_to_true():
    # -- HBJSON written by v1.33.92..v1.33.99 serialized default is_certified as null
    legacy_dict = BldgSegment().to_dict()
    legacy_dict["is_certified"] = None

    restored = BldgSegment.from_dict(legacy_dict)
    assert restored.is_certified is True
    assert restored.to_dict()["is_certified"] is True


def test_bldg_segment_is_certified_round_trip_duplicate_and_move():
    for value in (True, False):
        seg = BldgSegment()
        seg.is_certified = value

        data = seg.to_dict()
        assert data["is_certified"] is value
        restored = BldgSegment.from_dict(data)
        assert restored.is_certified is value
        assert restored.to_dict() == data

        copied = seg.duplicate()
        assert copied.is_certified is value
        assert copied.to_dict() == data

        moved = seg.move(Point3D(1, 0, 0))
        assert moved.is_certified is value


@pytest.mark.parametrize(
    "omitted_keys",
    [
        ("source_energy_factors",),
        ("co2e_factors",),
        ("source_energy_factors", "co2e_factors"),
    ],
)
def test_bldg_segment_from_dict_omitted_factors_preserves_defaults(omitted_keys):
    seg = BldgSegment()
    seg.source_energy_factors.add_factor(Factor("ELECTRICITY", 2.8, "KWH/KWH"))
    seg.co2e_factors.add_factor(Factor("ELECTRICITY", 400.0, "G/KWH"))

    d = seg.to_dict()
    for key in omitted_keys:
        del d[key]

    restored = BldgSegment.from_dict(d)

    if "source_energy_factors" in omitted_keys:
        assert restored.source_energy_factors.factors == []
        assert restored.source_energy_factors.name == "Source_Energy"
    else:
        assert restored.source_energy_factors.get_factor("ELECTRICITY").value == 2.8

    if "co2e_factors" in omitted_keys:
        assert restored.co2e_factors.factors == []
        assert restored.co2e_factors.name == "CO2"
    else:
        assert restored.co2e_factors.get_factor("ELECTRICITY").value == 400.0

    round_tripped = restored.to_dict()
    for key in omitted_keys:
        assert round_tripped[key] == {"factors": []}


@pytest.mark.parametrize(
    "none_keys",
    [
        ("source_energy_factors",),
        ("co2e_factors",),
        ("source_energy_factors", "co2e_factors"),
    ],
)
def test_bldg_segment_from_dict_none_factors_preserves_defaults(none_keys):
    d = BldgSegment().to_dict()
    for key in none_keys:
        d[key] = None

    restored = BldgSegment.from_dict(d)

    if "source_energy_factors" in none_keys:
        assert restored.source_energy_factors.factors == []
        assert restored.source_energy_factors.name == "Source_Energy"
    if "co2e_factors" in none_keys:
        assert restored.co2e_factors.factors == []
        assert restored.co2e_factors.name == "CO2"


@pytest.mark.parametrize("base_patch", [{}, {"identifier": None, "display_name": None}])
def test_set_points_from_dict_missing_or_none_identifier_keeps_generated_uuid(base_patch):
    d = SetPoints().to_dict()
    del d["identifier"]
    del d["display_name"]
    d.update(base_patch)

    restored = SetPoints.from_dict(d)
    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.display_name == restored.identifier


@pytest.mark.parametrize("base_patch", [{}, {"identifier": None, "display_name": None}])
def test_summer_ventilation_from_dict_missing_or_none_identifier_keeps_generated_uuid(base_patch):
    d = SummerVentilation().to_dict()
    del d["identifier"]
    del d["display_name"]
    d.update(base_patch)

    restored = SummerVentilation.from_dict(d)
    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.display_name == restored.identifier


@pytest.mark.parametrize("base_patch", [{}, {"identifier": None, "name": None}])
def test_bldg_segment_from_dict_missing_or_none_identifier_keeps_defaults(base_patch):
    d = BldgSegment().to_dict()
    del d["identifier"]
    del d["name"]
    d.update(base_patch)

    restored = BldgSegment.from_dict(d)
    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.display_name == "Unnamed_Bldg_Segment"


@pytest.mark.parametrize(
    "cls, name_key",
    [
        (SetPoints, "display_name"),
        (SummerVentilation, "display_name"),
        (BldgSegment, "name"),
    ],
)
def test_bldg_segment_classes_from_dict_empty_name_and_user_data_isolation(cls, name_key):
    d = cls().to_dict()
    d["identifier"] = "explicit-id"
    d[name_key] = ""
    d["user_data"] = {"k": "v"}

    restored = cls.from_dict(d)
    d["user_data"]["k"] = "mutated"

    assert restored.identifier == "explicit-id"
    assert restored.display_name == ""
    assert restored.to_dict()[name_key] == ""
    assert restored.user_data == {"k": "v"}

    d["user_data"] = None
    assert cls.from_dict(d).user_data == {}
