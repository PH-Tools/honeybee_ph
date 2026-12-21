# -*- coding: utf-8 -*-
"""Shared collections v2 phase 08: each Exhaust Ventilator is one read-only installation shared by the HB Rooms it serves.

The store and identity rules are the ones PV arrays and Supportive Devices use (test_renewable_sharing.py,
test_supportive_sharing.py).
https://github.com/PH-Tools/honeybee_ph/issues/219
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.properties.room import RoomPhHvacProperties
from honeybee_phhvac.supportive_device import PhSupportiveDevice
from honeybee_phhvac.ventilation import (
    ExhaustVentDryer,
    ExhaustVentKitchenHood,
    ExhaustVentUserDefined,
    PhVentilationSystem,
)

from ._v1_hbjson import as_v1

DEVICE_CLASSES = [ExhaustVentDryer, ExhaustVentKitchenHood, ExhaustVentUserDefined]
every_type = pytest.mark.parametrize("device_class", DEVICE_CLASSES)


def _fan(device_class=ExhaustVentUserDefined, flow=0.05, minutes=60.0, quantity=1, name="Fan", identifier=None):
    device = device_class()
    if identifier:
        device.identifier = identifier
    device.display_name = name
    device.exhaust_flow_rate_m3s = flow
    device.annual_runtime_minutes = minutes
    device.quantity = quantity
    return device


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _held(room):
    return sorted(room.properties.ph_hvac.exhaust_vent_devices)


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def _reload(model):
    return Model.from_dict(_json(model))


def _model(*devices_per_room):
    """One HB Room per argument, each served by the devices given for it (shared, as the GH components assign them)."""
    rooms = _rooms("ABCDEFGHIJ"[: len(devices_per_room)])
    shared = {}
    for room, devices in zip(rooms, devices_per_room):
        for device in devices:
            room.properties.ph_hvac.add_exhaust_vent_device(shared.setdefault(id(device), device.as_read_only()))
    return Model("m", rooms)


def _devices(model):
    return model.properties.ph_hvac.exhaust_vent_devices


def _hvac(data):
    return data["properties"]["ph_hvac"]


def _room_hvac(data, i):
    return data["rooms"][i]["properties"]["ph_hvac"]


# -----------------------------------------------------------------------------
# -- Sharing, protection and identity


@every_type
@pytest.mark.parametrize("quantity", [0, 1, 3])
def test_one_device_on_one_or_five_hb_rooms_is_one_installation_of_its_type(device_class, quantity):
    fan = _fan(device_class, quantity=quantity)
    for n in (1, 5):
        model = _model(*([fan] for _ in range(n)))
        for m in (model, model.duplicate(), copy.deepcopy(model), _reload(model)):
            (held,) = _devices(m)
            assert type(held) is device_class and held.has_same_configuration(fan)
            assert held.is_read_only and all(_held(r)[0] is held for r in m.rooms)


@every_type
@pytest.mark.parametrize(
    "edit",
    [
        lambda d: setattr(d, "quantity", 3),
        lambda d: setattr(d, "exhaust_flow_rate_m3s", 1.0),
        lambda d: setattr(d, "identifier", "other"),
        lambda d: d.user_data.update({"k": 1}),
    ],
    ids=["quantity", "flow", "identifier", "user_data"],
)
def test_a_held_device_refuses_every_in_place_edit_and_the_input_stays_editable(device_class, edit):
    fan, room = _fan(device_class), _rooms("A")[0]
    room.properties.ph_hvac.add_exhaust_vent_device(fan)
    before = _held(room)[0].to_dict()

    with pytest.raises(ReadOnlyError, match="remove_exhaust_vent_device"):
        edit(_held(room)[0])
    edit(fan)
    assert _held(room)[0].to_dict() == before


def test_the_held_set_refuses_the_direct_add_older_components_used():
    room = _rooms("A")[0]
    with pytest.raises(ReadOnlyError, match=r"ph_hvac.add_exhaust_vent_device\(device\)"):
        room.properties.ph_hvac.exhaust_vent_devices.add(_fan())
    assert _held(room) == []


@every_type
def test_duplicate_shares_nothing_with_a_held_device(device_class):
    fan = _fan(device_class, quantity=3)
    fan.user_data = {"nested": {"a": 1}}
    held = fan.as_read_only()
    copied = held.duplicate()

    assert type(copied) is device_class and copied.has_same_configuration(held)
    copied.user_data["nested"]["a"] = 2
    assert held.user_data["nested"]["a"] == 1 and not copied.is_read_only


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
@pytest.mark.parametrize(
    "a, b, field",
    [
        ({"flow": 0.05}, {"flow": 0.1}, "exhaust_flow_rate_m3s"),
        ({"minutes": 0.0}, {"minutes": 60.0}, "annual_runtime_minutes"),
        ({"quantity": 1}, {"quantity": 2}, "quantity"),
        ({"device_class": ExhaustVentDryer}, {"device_class": ExhaustVentKitchenHood}, "type"),
    ],
)
def test_two_different_devices_under_one_identifier_are_refused_in_either_order(a, b, field, order):
    devices = [_fan(identifier="e-1", **a), _fan(identifier="e-1", **b)]
    model = _model([devices[order[0]]], [devices[order[1]]])

    with pytest.raises(ValueError, match="Two different Exhaust Ventilators.*" + field) as err:
        _devices(model)
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    with pytest.raises(ValueError, match=field):  # -- And on one HB Room, keeping the first
        model.rooms[0].properties.ph_hvac.add_exhaust_vent_device(devices[order[1]])
    assert _held(model.rooms[0])[0].has_same_configuration(devices[order[0]])


def test_three_equal_devices_with_their_own_identifiers_stay_three():
    fans = [_fan() for _ in range(3)]

    assert len(_devices(_reload(_model(fans, fans[:1])))) == 3


def test_removing_a_device_stops_it_serving_that_hb_room_only():
    dryer, hood = _fan(ExhaustVentDryer), _fan(ExhaustVentKitchenHood)
    model = _model([dryer], [dryer, hood])

    model.rooms[1].properties.ph_hvac.remove_exhaust_vent_device(hood)
    assert [d.identifier for d in _devices(_reload(model))] == [dryer.identifier]
    model.rooms[0].properties.ph_hvac.clear_systems()
    assert _held(model.rooms[0]) == [] and len(_held(model.rooms[1])) == 1
    with pytest.raises(KeyError, match="does not serve HB Room 'A'"):
        model.rooms[0].properties.ph_hvac.remove_exhaust_vent_device(dryer.identifier)


def test_none_adds_nothing_and_another_kind_of_device_is_refused():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_exhaust_vent_device(None)
    assert hvac.exhaust_vent_devices == frozenset()

    for other in (PhSupportiveDevice(), PhVentilationSystem()):
        with pytest.raises(TypeError, match="Expected a _ExhaustVentilatorBase"):
            hvac.add_exhaust_vent_device(other)


# -----------------------------------------------------------------------------
# -- Copies of a building


@every_type
def test_a_prefix_makes_a_new_device_shared_by_the_copied_hb_rooms_and_a_blank_one_keeps_it(device_class):
    fan = _fan(device_class, quantity=3)
    model = _model([fan], [fan])
    plain, prefixed = model.duplicate(), model.duplicate()
    for room in plain.rooms:
        room.add_prefix("")
    for room in prefixed.rooms:
        room.add_prefix("Bldg2")

    assert len(_devices(Model("site", model.rooms + plain.rooms))) == 1
    assert len(_devices(Model("site", model.rooms + prefixed.rooms))) == 2
    (new,) = _devices(_reload(prefixed))
    assert new.identifier != fan.identifier
    assert dict(new.to_dict(), identifier=None) == dict(fan.to_dict(), identifier=None)


def test_transforms_and_units_keep_the_devices():
    fan = _fan()
    model = _model([fan], [fan])
    model.move(Vector3D(1, 2, 0))
    model.convert_to_units("Feet")

    (held,) = _devices(_reload(model))
    assert held.has_same_configuration(fan)


# -----------------------------------------------------------------------------
# -- HBJSON


def _v2_data():
    dryer = _fan(ExhaustVentDryer, name="Dryer", quantity=2)
    off = _fan(ExhaustVentKitchenHood, 0.0, 0.0, 0, "Off")
    return _json(_model([dryer], [dryer, off], [])), dryer, off


def test_v2_writes_each_device_once_and_keeps_every_type_and_value():
    data, dryer, off = _v2_data()

    assert [d["device_class_name"] for d in _hvac(data)["exhaust_vent_devices"]] == [
        "ExhaustVentDryer",
        "ExhaustVentKitchenHood",
    ]
    assert [_room_hvac(data, i)["exhaust_vent_device_ids"] for i in range(3)] == [
        [dryer.identifier],
        sorted([dryer.identifier, off.identifier]),
        [],
    ]
    assert all("exhaust_vent_devices" not in _room_hvac(data, i) for i in range(3))

    model = Model.from_dict(data)
    by_id = dict((d.identifier, d) for d in _held(model.rooms[1]))
    assert by_id[dryer.identifier] is _held(model.rooms[0])[0]
    assert by_id[dryer.identifier].has_same_configuration(dryer)
    assert by_id[off.identifier].has_same_configuration(off)  # -- Explicit zeros included
    assert _json(model) == data


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda d: _room_hvac(d, 0).pop("exhaust_vent_device_ids"), "no 'exhaust_vent_device_ids'"),
        (lambda d: _room_hvac(d, 0).update(exhaust_vent_device_ids=["missing"]), "does not define"),
        (lambda d: _room_hvac(d, 0).update(exhaust_vent_devices=[]), "must link to its Exhaust Ventilator by"),
        (lambda d: _room_hvac(d, 1).update(exhaust_vent_device_ids=[]), "No HB Room uses Exhaust Ventilators"),
        (lambda d: _hvac(d)["exhaust_vent_devices"][0].update(device_class_name="Fan"), "Unknown HBPH-Exhaust"),
    ],
    ids=["missing link", "dangling", "inline in v2", "unused", "unknown type"],
)
def test_the_v2_reader_refuses_broken_links_and_unknown_types(edit, message):
    data = _v2_data()[0]
    edit(data)

    with pytest.raises(Exception, match=message):  # -- Honeybee re-raises as Exception
        Model.from_dict(data)


def test_a_link_whose_model_extension_is_missing_is_refused():
    data = _v2_data()[0]
    del data["properties"]["ph_hvac"]
    for i in range(3):
        for link in [k for k in _room_hvac(data, i) if k.endswith(("_id", "_ids")) and k != "exhaust_vent_device_ids"]:
            del _room_hvac(data, i)[link]

    with pytest.raises(Exception, match="by 'exhaust_vent_device_ids'"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_devices_and_refuses_a_detached_link():
    room = _model([_fan(ExhaustVentKitchenHood)]).rooms[0]
    assert _held(Room.from_dict(room.to_dict()))[0].has_same_configuration(_held(room)[0])

    hvac_dict = {"type": "RoomPhHvacPropertiesAbridged", "exhaust_vent_device_ids": []}
    with pytest.raises(ValueError, match="Exhaust Ventilator reference needs its HB Model"):
        RoomPhHvacProperties.from_dict(hvac_dict, None)


@pytest.mark.parametrize("migrated", [True, False], ids=["v1", "registry 2 before exhaust moved"])
def test_embedded_copies_load_as_one_shared_device(migrated):
    data, dryer, _ = _v2_data()
    if migrated:
        data = as_v1(data)
    else:
        definitions = dict((d["identifier"], d) for d in _hvac(data).pop("exhaust_vent_devices"))
        for i in range(3):
            rm_hvac = _room_hvac(data, i)
            ids = rm_hvac.pop("exhaust_vent_device_ids")
            rm_hvac["exhaust_vent_devices"] = [copy.deepcopy(definitions[k]) for k in ids]

    model = Model.from_dict(data)
    assert _held(model.rooms[0])[0].has_same_configuration(dryer)
    assert any(d is _held(model.rooms[0])[0] for d in _held(model.rooms[1]))
    assert _held(model.rooms[2]) == [] and len(_devices(model)) == 2


def test_v1_conflicting_copies_under_one_identifier_are_refused():
    fan = _fan()
    data = as_v1(_json(_model([fan], [fan])))
    _room_hvac(data, 1)["exhaust_vent_devices"][0]["exhaust_flow_rate_m3s"] = 0.5

    with pytest.raises(Exception, match="exhaust_flow_rate_m3s"):
        Model.from_dict(data)


# -----------------------------------------------------------------------------
# -- Several kinds of device on one HB Room


def test_a_direct_room_load_replaces_the_devices_and_one_that_fails_changes_none():
    hvac = _rooms("A")[0].properties.ph_hvac
    pump = PhSupportiveDevice()
    pump.identifier = "e"  # -- Another kind of device may use the same identifier
    hvac.add_supportive_device(pump)
    hvac.add_exhaust_vent_device(_fan(identifier="e"))
    given = {"exhaust_vent_devices": {"q": _fan(identifier="q")}}

    def held():
        return [d.identifier for devices in (hvac.exhaust_vent_devices, hvac.supportive_devices) for d in devices]

    for broken in ({"exhaust_vent_device_ids": ["q", "x"]}, {"supportive_device_ids": ["x"]}):
        with pytest.raises(ValueError, match="'x', which is not given"):
            hvac.apply_properties_from_dict(dict({"id_num": 0, "exhaust_vent_device_ids": ["q"]}, **broken), given)
        assert held() == ["e", "e"]
    hvac.apply_properties_from_dict({"id_num": 0, "exhaust_vent_device_ids": ["q"]}, given)
    assert held() == ["q"]
