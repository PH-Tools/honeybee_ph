from uuid import uuid4

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
from ladybug_geometry.geometry3d.polyline import LineSegment3D

from honeybee_energy_ph.construction import thermal_bridge
from honeybee_ph_utils.enumerables import ValueNotAllowedError


def test_default_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    assert tb1.length == pytest.approx(1.0)
    assert tb1.is_interior_pipe is False


def test_PhThermalBridge_to_from_dict_roundtrip():
    geometry = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.display_name = "test"
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8
    tb1.is_interior_pipe = True
    tb1.user_data["test_key"] = "test_value"

    tb1_dict = tb1.to_dict()
    tb2 = thermal_bridge.PhThermalBridge.from_dict(tb1_dict)
    tb2_dict = tb2.to_dict()

    assert tb1_dict == tb2_dict
    assert tb1 is not tb2
    assert tb1.geometry == tb2.geometry
    assert tb1.group_type == tb2.group_type
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.identifier == tb2.identifier
    assert "test_key" in tb2.user_data
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.is_interior_pipe == tb2.is_interior_pipe
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value


def test_PhThermalBridge_from_legacy_dict_without_interior_pipe():
    """Old HBJSON without the 'is_interior_pipe' key should default to False."""
    geometry = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1_dict = tb1.to_dict()
    del tb1_dict["is_interior_pipe"]

    tb2 = thermal_bridge.PhThermalBridge.from_dict(tb1_dict)
    assert tb2.is_interior_pipe is False


def test_PhThermalBridge_duplicate():
    geometry = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.display_name = "test"
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8
    tb1.is_interior_pipe = True
    tb1.user_data["test_key"] = "test_value"

    tb2 = tb1.duplicate()

    assert tb1 is not tb2
    assert tb1.geometry == tb2.geometry
    assert tb1.group_type == tb2.group_type
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.is_interior_pipe == tb2.is_interior_pipe
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value
    assert tb1.identifier == tb2.identifier
    assert "test_key" in tb2.user_data


# ----


def test_PhThermalBridgeType_15_from_int():
    t = thermal_bridge.PhThermalBridgeType(15)
    assert t.number == 15
    assert t.value == "15-AMBIENT"


def test_PhThermalBridgeType_15_from_num_str():
    t = thermal_bridge.PhThermalBridgeType("15")
    assert t.number == 15
    assert t.value == "15-AMBIENT"


def test_PhThermalBridgeType_15_from_full_str():
    t = thermal_bridge.PhThermalBridgeType("15-AMBIENT")
    assert t.number == 15
    assert t.value == "15-AMBIENT"


@pytest.mark.parametrize(
    "invalid",
    list(range(15)) + ["0", "14", " 7 ", 0.0, 14.0, ""],
)
def test_PhThermalBridgeType_rejects_placeholders_on_init(invalid):
    with pytest.raises(ValueNotAllowedError) as exc_info:
        thermal_bridge.PhThermalBridgeType(invalid)

    msg = str(exc_info.value)
    assert "''" not in msg
    assert "Valid input: ['15-Ambient', '16-Perimeter', '17-FS/BC']" in msg


@pytest.mark.parametrize(
    "invalid",
    [0, 1, 14, "0", "14", " 7 ", 0.0, 14.0, ""],
)
def test_PhThermalBridgeType_rejects_placeholders_on_value_mutation(invalid):
    tb_type = thermal_bridge.PhThermalBridgeType("16-Perimeter")

    with pytest.raises(ValueNotAllowedError) as exc_info:
        tb_type.value = invalid

    assert tb_type.value == "16-PERIMETER"
    assert tb_type.number == 16
    assert "Valid input: ['15-Ambient', '16-Perimeter', '17-FS/BC']" in str(exc_info.value)


@pytest.mark.parametrize(
    "raw_value, expected_value, expected_number",
    [
        (15, "15-AMBIENT", 15),
        (16, "16-PERIMETER", 16),
        (17, "17-FS/BC", 17),
        ("15-Ambient", "15-AMBIENT", 15),
        ("16-Perimeter", "16-PERIMETER", 16),
        ("17-FS/BC", "17-FS/BC", 17),
    ],
)
def test_PhThermalBridgeType_accepts_valid_values_and_round_trips(raw_value, expected_value, expected_number):
    tb_type = thermal_bridge.PhThermalBridgeType(15)
    tb_type.value = raw_value
    assert tb_type.value == expected_value
    assert tb_type.number == expected_number

    restored = thermal_bridge.PhThermalBridgeType.from_dict(tb_type.to_dict())
    assert restored == tb_type
    assert restored.value == expected_value
    assert restored.number == expected_number


@pytest.mark.parametrize("legacy_dict", [{"value": ""}, {}])
def test_PhThermalBridgeType_from_dict_legacy_blank_falls_back_to_ambient(legacy_dict):
    restored = thermal_bridge.PhThermalBridgeType.from_dict(legacy_dict)
    assert restored.value == "15-AMBIENT"
    assert restored.number == 15


def test_PhThermalBridgeType_from_dict_still_rejects_invalid_non_blank_values():
    for invalid in (0, 14, "INVALID", None):
        with pytest.raises(ValueNotAllowedError):
            thermal_bridge.PhThermalBridgeType.from_dict({"value": invalid})


def test_legacy_model_with_blank_thermal_bridge_group_type_loads():
    room = Room.from_box("room_1", 5, 5, 3)
    tb = thermal_bridge.PhThermalBridge("tb_legacy", LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0)))
    tb_dict = tb.to_dict()
    tb_dict["_group_type"] = {"value": ""}

    # -- A v1 file: the run is stored on the Building Segment and there is no format_version.
    model_dict = Model("legacy_tb_model", [room]).to_dict()
    ph = model_dict["properties"]["ph"]
    for key in ("format_version", "thermal_bridge_collections", "thermal_bridges", "foundations"):
        del ph[key]
    del model_dict["rooms"][0]["properties"]["ph"]["thermal_bridge_collection_id"]
    del model_dict["rooms"][0]["properties"]["ph"]["ph_foundation_ids"]
    ph["bldg_segments"] = ph.pop("building_segments")
    ph["bldg_segments"][0]["thermal_bridges"] = {"tb_legacy": tb_dict}

    reloaded = Model.from_dict(model_dict)
    reloaded_tb = reloaded.rooms[0].properties.ph.thermal_bridges["tb_legacy"]
    assert reloaded_tb.group_type.value == "15-AMBIENT"
    assert reloaded_tb.group_type.number == 15


# ---


def test_move_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Vector3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8

    tb2 = tb1.move(
        moving_vec3D=Vector3D(1, 1, 0),
    )

    assert tb1 is not tb2
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value


def test_rotate_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Vector3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8

    tb2 = tb1.rotate(
        axis_vec3D=Vector3D(0, 0, 1),
        angle_degrees=90,
        origin_pt3D=Point3D(0, 0, 0),
    )

    assert tb1 is not tb2
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value


def test_rotate_xy_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Vector3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8

    tb2 = tb1.rotate_xy(
        angle_degrees=90,
        origin_pt3D=Point3D(0, 0, 0),
    )

    assert tb1 is not tb2
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value


def test_reflect_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Vector3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8

    tb2 = tb1.reflect(plane=Plane(Vector3D(0, 0, 1), Point3D(0, 0, 0)))

    assert tb1 is not tb2
    assert tb1.length == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value


def test_scale_PhThermalBridge():
    geometry = LineSegment3D(Point3D(0, 0, 0), Point3D(1, 0, 0))
    tb1 = thermal_bridge.PhThermalBridge(str(uuid4()), geometry)
    tb1.quantity = 2
    tb1.group_type = "16-Perimeter"
    tb1.psi_value = 0.2
    tb1.fRsi_value = 0.8

    tb2 = tb1.scale(2)

    assert tb1 is not tb2
    assert tb1.length * 2 == tb2.length
    assert tb1.display_name == tb2.display_name
    assert tb1.quantity == tb2.quantity
    assert tb1.psi_value == tb2.psi_value
    assert tb1.fRsi_value == tb2.fRsi_value
    assert tb1.group_type == tb2.group_type
    assert tb1.group_type.value == tb2.group_type.value
