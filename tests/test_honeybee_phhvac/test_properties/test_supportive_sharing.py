# -*- coding: utf-8 -*-
"""Shared collections v2 phase 07: each Supportive Device is one read-only installation shared by the HB Rooms it serves.

The store and identity rules are the ones PV arrays use (test_renewable_sharing.py).
https://github.com/PH-Tools/honeybee_ph/issues/217
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.properties.room import RoomPhHvacProperties
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from honeybee_phhvac.supportive_device import PhSupportiveDevice

from ._v1_hbjson import as_v1


def _pump(watts=10.0, khrs=1.0, quantity=2, name="Pump", identifier=None, device_type=4, **settings):
    device = PhSupportiveDevice()
    if identifier:
        device.identifier = identifier
    device.display_name = name
    device.device_type = device_type  # -- Seeds the heat-gain profile, so it is set first
    device.quantity = quantity
    device.norm_energy_demand_W = watts
    device.annual_period_operation_khrs = khrs
    for key, value in settings.items():
        setattr(device, key, value)
    return device


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _held(room):
    return sorted(room.properties.ph_hvac.supportive_devices)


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
            room.properties.ph_hvac.add_supportive_device(shared.setdefault(id(device), device.as_read_only()))
    return Model("m", rooms)


def _kwh(model):
    return sum(
        d.quantity * d.norm_energy_demand_W * d.annual_period_operation_khrs
        for d in model.properties.ph_hvac.supportive_devices
    )


def _hvac(data):
    return data["properties"]["ph_hvac"]


def _room_hvac(data, i):
    return data["rooms"][i]["properties"]["ph_hvac"]


# -----------------------------------------------------------------------------
# -- Sharing, protection and identity


def test_two_10_w_units_for_1000_hours_are_20_kwh_on_one_or_five_hb_rooms():
    pump = _pump()
    for n in (1, 5):
        model = _model(*([pump] for _ in range(n)))
        for m in (model, model.duplicate(), copy.deepcopy(model), _reload(model)):
            assert len(m.properties.ph_hvac.supportive_devices) == 1
            assert _kwh(m) == 20.0
            assert all(_held(r)[0] is _held(m.rooms[0])[0] for r in m.rooms)


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: setattr(d, "norm_energy_demand_W", 50),
        lambda d: setattr(d, "device_type", 6),
        lambda d: setattr(d, "identifier", "other"),
        lambda d: d.user_data.update({"k": 1}),
    ],
    ids=["power", "device_type", "identifier", "user_data"],
)
def test_a_held_device_refuses_every_in_place_edit_and_the_input_stays_editable(edit):
    pump, room = _pump(), _rooms("A")[0]
    room.properties.ph_hvac.add_supportive_device(pump)
    before = _held(room)[0].to_dict()

    with pytest.raises(ReadOnlyError, match="remove_supportive_device"):
        edit(_held(room)[0])
    edit(pump)
    assert _held(room)[0].to_dict() == before


def test_the_held_set_refuses_changes_and_names_the_methods_to_use():
    room = _rooms("A")[0]
    with pytest.raises(ReadOnlyError, match="add_supportive_device"):
        room.properties.ph_hvac.supportive_devices.add(_pump())


def test_duplicate_shares_nothing_with_a_held_device():
    held = _pump(user_data={"nested": {"a": 1}}).as_read_only()
    copied = held.duplicate()

    copied.user_data["nested"]["a"] = 2
    assert held.user_data["nested"]["a"] == 1
    assert not copied.is_read_only


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
@pytest.mark.parametrize(
    "a, b, field",
    [
        ({"watts": 10}, {"watts": 50}, "norm_energy_demand_W"),
        ({"khrs": 1.0}, {"khrs": 2.0}, "annual_period_operation_khrs"),
        ({"quantity": 1}, {"quantity": 2}, "quantity"),
        ({"device_type": 4}, {"device_type": 10}, "device_type"),
        ({"in_conditioned_space": True}, {"in_conditioned_space": False}, "in_conditioned_space"),
        ({"ihg_utilization_factor": 0.0}, {"ihg_utilization_factor": 1.0}, "ihg_utilization_factor"),
        ({"ihg_usage_profile": 2}, {"ihg_usage_profile": 1}, "ihg_usage_profile"),
    ],
)
def test_two_different_devices_under_one_identifier_are_refused_in_either_order(a, b, field, order):
    devices = [_pump(identifier="p-1", **a), _pump(identifier="p-1", **b)]
    model = _model([devices[order[0]]], [devices[order[1]]])

    with pytest.raises(ValueError, match="Two different Supportive Devices.*" + field) as err:
        model.properties.ph_hvac.supportive_devices
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    with pytest.raises(ValueError, match=field):  # -- And on one HB Room, keeping the first
        model.rooms[0].properties.ph_hvac.add_supportive_device(devices[order[1]])
    assert _held(model.rooms[0])[0].has_same_configuration(devices[order[0]])


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_equal_devices_with_their_own_identifiers_stay_separate(order):
    pumps = [_pump(), _pump()]
    model = _model([pumps[order[0]], pumps[order[1]]], [pumps[order[1]]])

    assert len(_reload(model).properties.ph_hvac.supportive_devices) == 2
    assert _kwh(_reload(model)) == 40.0


def test_removing_the_last_carrier_removes_the_load():
    pump, fan = _pump(), _pump(5, name="Fan")
    model = _model([pump], [pump, fan])
    assert _kwh(model) == 30.0

    model.rooms[1].properties.ph_hvac.remove_supportive_device(fan)
    assert _kwh(_reload(model)) == 20.0
    with pytest.raises(KeyError, match="does not serve HB Room 'A'"):
        model.rooms[0].properties.ph_hvac.remove_supportive_device(fan.identifier)


def test_none_adds_nothing_and_another_kind_of_device_is_refused():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_supportive_device(None)
    assert hvac.supportive_devices == frozenset()

    pv = PhPhotovoltaicDevice()
    with pytest.raises(TypeError, match="Expected a PhSupportiveDevice"):
        hvac.add_supportive_device(pv)
    with pytest.raises(TypeError, match="Supportive Device or its identifier"):
        hvac.remove_supportive_device(pv)


def test_clear_systems_leaves_the_other_hb_rooms_served():
    pump = _pump()
    model = _model([pump], [pump])
    model.rooms[0].properties.ph_hvac.clear_systems()

    assert _held(model.rooms[0]) == [] and _kwh(model) == 20.0


def test_a_supportive_device_and_a_pv_array_may_share_an_identifier():
    room = _rooms("A")[0]
    pv = PhPhotovoltaicDevice()
    pv.identifier = "x"
    room.properties.ph_hvac.add_supportive_device(_pump(identifier="x"))
    room.properties.ph_hvac.add_renewable_device(pv)

    hvac = _reload(Model("m", [room])).rooms[0].properties.ph_hvac
    assert [type(d) for d in hvac.supportive_devices] == [PhSupportiveDevice]
    assert [type(d) for d in hvac.renewable_devices] == [PhPhotovoltaicDevice]


# -----------------------------------------------------------------------------
# -- Copies of a building


def test_a_prefix_makes_a_new_device_shared_by_the_copied_hb_rooms_and_a_blank_one_keeps_it():
    pump = _pump(device_type=6, ihg_usage_profile=1)  # -- An explicit profile, not the type's default
    model = _model([pump], [pump])
    plain, prefixed = model.duplicate(), model.duplicate()
    for room in plain.rooms:
        room.add_prefix("")
    for room in prefixed.rooms:
        room.add_prefix("Bldg2")

    assert _kwh(Model("site", model.rooms + plain.rooms)) == 20.0
    assert _kwh(Model("site", model.rooms + prefixed.rooms)) == 40.0
    (new,) = _reload(prefixed).properties.ph_hvac.supportive_devices
    assert new.identifier != pump.identifier and new.ihg_usage_profile == 1


def test_transforms_and_units_keep_the_devices():
    pump = _pump()
    model = _model([pump], [pump])
    model.move(Vector3D(1, 2, 0))
    model.convert_to_units("Feet")

    (held,) = _reload(model).properties.ph_hvac.supportive_devices
    assert held.has_same_configuration(pump)


# -----------------------------------------------------------------------------
# -- HBJSON


def _v2_data():
    pump = _pump(name="Pump", ihg_usage_profile=3)
    off = _pump(0.0, 0.0, 0, "Off", device_type=10, in_conditioned_space=False, ihg_utilization_factor=0.0)
    return _json(_model([pump], [pump, off], [])), pump, off


def test_v2_writes_each_device_once_and_keeps_every_value():
    data, pump, off = _v2_data()

    assert len(_hvac(data)["supportive_devices"]) == 2
    assert [_room_hvac(data, i)["supportive_device_ids"] for i in range(3)] == [
        [pump.identifier],
        sorted([pump.identifier, off.identifier]),
        [],
    ]
    assert all("supportive_devices" not in _room_hvac(data, i) for i in range(3))

    model = Model.from_dict(data)
    by_id = dict((d.identifier, d) for d in _held(model.rooms[1]))
    assert by_id[pump.identifier] is _held(model.rooms[0])[0] and by_id[pump.identifier].is_read_only
    assert by_id[pump.identifier].has_same_configuration(pump)
    assert by_id[off.identifier].has_same_configuration(off)  # -- Explicit zeros and False included
    assert _json(model) == data


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda d: _room_hvac(d, 0).pop("supportive_device_ids"), "no 'supportive_device_ids'"),
        (lambda d: _room_hvac(d, 0).update(supportive_device_ids=["missing"]), "does not define"),
        (lambda d: _room_hvac(d, 0).update(supportive_devices=[]), "must link to its Supportive Device by"),
        (lambda d: _room_hvac(d, 1).update(supportive_device_ids=[]), "No HB Room uses Supportive Devices"),
        (
            lambda d: _hvac(d)["supportive_devices"].append(copy.deepcopy(_hvac(d)["supportive_devices"][0])),
            "twice",
        ),
    ],
    ids=["missing link", "dangling", "inline in v2", "unused", "defined twice"],
)
def test_the_v2_reader_refuses_broken_links(edit, message):
    data = _v2_data()[0]
    edit(data)

    with pytest.raises(Exception, match=message):  # -- Honeybee re-raises as Exception
        Model.from_dict(data)


def test_a_link_whose_model_extension_is_missing_is_refused():
    data = _v2_data()[0]
    del data["properties"]["ph_hvac"]
    for i in range(3):
        for other in ("ventilation_system_id", "hot_water_system_id", "renewable_device_ids"):
            del _room_hvac(data, i)[other]

    with pytest.raises(Exception, match="by 'supportive_device_ids'"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_devices_and_refuses_a_detached_link():
    room = _model([_pump()]).rooms[0]
    assert _held(Room.from_dict(room.to_dict()))[0].has_same_configuration(_held(room)[0])

    hvac_dict = {"type": "RoomPhHvacPropertiesAbridged", "supportive_device_ids": []}
    with pytest.raises(ValueError, match="Supportive Device reference needs its HB Model"):
        RoomPhHvacProperties.from_dict(hvac_dict, None)


def test_a_direct_room_load_replaces_the_devices_and_refuses_one_that_is_not_given():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_supportive_device(_pump(identifier="p"))
    given = {"supportive_devices": {"q": _pump(identifier="q")}}

    with pytest.raises(ValueError, match="Supportive Device 'x', which is not given"):
        hvac.apply_properties_from_dict({"id_num": 0, "supportive_device_ids": ["q", "x"]}, given)
    assert [d.identifier for d in hvac.supportive_devices] == ["p"]
    hvac.apply_properties_from_dict({"id_num": 0, "supportive_device_ids": ["q"]}, given)
    assert [d.identifier for d in hvac.supportive_devices] == ["q"]


def test_v1_embedded_copies_load_as_one_shared_device():
    data, pump, _ = _v2_data()
    rooms = Model.from_dict(as_v1(data)).rooms

    assert _held(rooms[0])[0].has_same_configuration(pump)
    assert any(d is _held(rooms[0])[0] for d in _held(rooms[1]))
    assert _held(rooms[2]) == [] and _kwh(Model("m", rooms)) == 20.0


def test_v1_copies_that_differ_only_in_omitted_legacy_defaults_agree():
    pump = _pump(device_type=6)  # -- A DHW pump: heat gain already counted in the distribution (profile 4)
    data = as_v1(_json(_model([pump], [pump])))
    for key in ("ihg_usage_profile", "ihg_utilization_factor", "user_data"):
        del _room_hvac(data, 0)["supportive_devices"][0][key]

    (held,) = Model.from_dict(data).properties.ph_hvac.supportive_devices
    assert held.ihg_usage_profile == 4 and held.ihg_utilization_factor == 1.0


def test_v1_conflicting_copies_under_one_identifier_are_refused():
    pump = _pump()
    data = as_v1(_json(_model([pump], [pump])))
    _room_hvac(data, 1)["supportive_devices"][0]["norm_energy_demand_W"] = 50

    with pytest.raises(Exception, match="norm_energy_demand_W"):
        Model.from_dict(data)


def test_a_registry_2_file_written_before_supportive_devices_moved_still_reads():
    data, pump, _ = _v2_data()
    definitions = dict((d["identifier"], d) for d in _hvac(data).pop("supportive_devices"))
    for i in range(3):
        rm_hvac = _room_hvac(data, i)
        rm_hvac["supportive_devices"] = [copy.deepcopy(definitions[k]) for k in rm_hvac.pop("supportive_device_ids")]

    rooms = Model.from_dict(data).rooms
    assert _held(rooms[0])[0].identifier == pump.identifier
    assert any(d is _held(rooms[0])[0] for d in _held(rooms[1]))


# -----------------------------------------------------------------------------
# -- Review round 1


def _served_by_both():
    hvac = _rooms("A")[0].properties.ph_hvac
    pv = PhPhotovoltaicDevice()
    pv.identifier = "roof"
    hvac.add_supportive_device(_pump(identifier="pump"))
    hvac.add_renewable_device(pv)
    return hvac


def _identifiers(hvac):
    return [d.identifier for held in (hvac.supportive_devices, hvac.renewable_devices) for d in held]


@pytest.mark.parametrize(
    "broken_link",
    [{"renewable_device_ids": ["missing"]}, {"ventilation_system_id": "missing"}, {"hot_water_system_id": "missing"}],
    ids=["PV", "ventilation", "hot water"],
)
def test_a_room_load_that_fails_on_another_link_changes_no_device(broken_link):
    hvac = _served_by_both()
    room_dict = dict({"id_num": 0, "supportive_device_ids": ["q"]}, **broken_link)

    with pytest.raises(ValueError, match="'missing', which is not given"):
        hvac.apply_properties_from_dict(room_dict, {"supportive_devices": {"q": _pump(identifier="q")}})
    assert _identifiers(hvac) == ["pump", "roof"]


def test_a_prefix_that_fails_on_a_pv_array_leaves_the_supportive_devices_in_place():
    from honeybee_phhvac.renewable_devices import PhRenewableEnergyDevice

    hvac = _served_by_both()
    hvac.remove_renewable_device("roof")
    base = PhRenewableEnergyDevice()  # -- duplicate() is not implemented on the base class
    base.identifier = "base"
    hvac.add_renewable_device(base)

    with pytest.raises(NotImplementedError):
        hvac.add_prefix("Bldg2")
    assert _identifiers(hvac) == ["pump", "base"]


def test_a_room_dict_with_both_links_and_embedded_devices_is_refused():
    room_dict = {"id_num": 0, "supportive_device_ids": [], "supportive_devices": [_pump().to_dict()]}

    with pytest.raises(ValueError, match="both 'supportive_device_ids' and 'supportive_devices'"):
        RoomPhHvacProperties(None).apply_properties_from_dict(room_dict, {})
