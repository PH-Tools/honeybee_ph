# -*- coding: utf-8 -*-
"""Shared collections v2 phase 09: each Heating System is one read-only installation shared by the HB Rooms it serves.

The store and identity rules are the ones the other devices use (test_renewable_sharing.py,
test_supportive_sharing.py, test_exhaust_sharing.py).
https://github.com/PH-Tools/honeybee_ph/issues/221
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac import fuels
from honeybee_phhvac.heat_pumps import PhHeatPumpAnnual
from honeybee_phhvac.heating import (
    PhHeatingDirectElectric,
    PhHeatingDistrict,
    PhHeatingFossilBoiler,
    PhHeatingWoodBoiler,
)
from honeybee_phhvac.properties.room import RoomPhHvacProperties
from honeybee_phhvac.supportive_device import PhSupportiveDevice

from ._v1_hbjson import as_v1

SYSTEM_CLASSES = [PhHeatingDirectElectric, PhHeatingFossilBoiler, PhHeatingWoodBoiler, PhHeatingDistrict]
every_type = pytest.mark.parametrize("system_class", SYSTEM_CLASSES)


def _heater(system_class=PhHeatingDirectElectric, coverage=1.0, name="Heater", identifier=None, **settings):
    system = system_class()
    if identifier:
        system.identifier = identifier
    system.display_name = name
    system.percent_coverage = coverage
    for key, value in settings.items():
        assert hasattr(system, key), key
        setattr(system, key, value)
    return system


def _every_setting_changed(system_class):
    """A system whose every setting differs from its default, explicit zeros included."""
    system = _heater(system_class, coverage=0.6)
    for key, value in vars(system).items():
        if key in ("_identifier", "_display_name", "user_data", "heating_type", "percent_coverage"):
            continue
        if key == "fuel":
            system.fuel = {
                PhHeatingFossilBoiler: fuels.OIL,
                PhHeatingWoodBoiler: fuels.WOOD_PELLET,
                PhHeatingDistrict: fuels.OIL_HS_0_PHC,
            }[system_class]
        elif isinstance(value, bool):
            setattr(system, key, not value)
        else:
            setattr(system, key, 12.5 if value is None else 0)
    system.user_data = {"nested": {"a": 1}}
    return system


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _held(room):
    return sorted(room.properties.ph_hvac.heating_systems)


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def _reload(model):
    return Model.from_dict(_json(model))


def _model(*systems_per_room):
    """One HB Room per argument, each served by the systems given for it (shared, as the GH components assign them)."""
    rooms = _rooms("ABCDEFGHIJ"[: len(systems_per_room)])
    shared = {}
    for room, systems in zip(rooms, systems_per_room):
        for system in systems:
            room.properties.ph_hvac.add_heating_system(shared.setdefault(id(system), system.as_read_only()))
    return Model("m", rooms)


def _systems(model):
    return model.properties.ph_hvac.heating_systems


def _hvac(data):
    return data["properties"]["ph_hvac"]


def _room_hvac(data, i):
    return data["rooms"][i]["properties"]["ph_hvac"]


# -----------------------------------------------------------------------------
# -- Sharing, protection and identity


@every_type
def test_one_system_on_one_or_five_hb_rooms_is_one_installation_with_every_setting_kept(system_class):
    heater = _every_setting_changed(system_class)
    for n in (1, 5):
        model = _model(*([heater] for _ in range(n)))
        for m in (model, model.duplicate(), copy.deepcopy(model), _reload(model)):
            (held,) = _systems(m)
            assert type(held) is system_class and held.has_same_configuration(heater)
            assert held.is_read_only and all(_held(r)[0] is held for r in m.rooms)


def test_a_wood_boiler_keeps_its_standard_run_power_through_its_dict():
    """v1 wrote 'power_standard_run' and never read it back."""
    boiler = _heater(PhHeatingWoodBoiler, power_standard_run=40)

    assert PhHeatingWoodBoiler.from_dict(boiler.to_dict()).power_standard_run == 40
    old = boiler.to_dict()
    del old["power_standard_run"]
    assert PhHeatingWoodBoiler.from_dict(old).power_standard_run is None


@every_type
@pytest.mark.parametrize(
    "edit",
    [
        lambda s: setattr(s, "percent_coverage", 0.1),
        lambda s: setattr(s, "identifier", "other"),
        lambda s: s.user_data.update({"k": 1}),
    ],
    ids=["coverage", "identifier", "user_data"],
)
def test_a_held_system_refuses_every_in_place_edit_and_the_input_stays_editable(system_class, edit):
    heater, room = _heater(system_class), _rooms("A")[0]
    room.properties.ph_hvac.add_heating_system(heater)
    before = _held(room)[0].to_dict()

    with pytest.raises(ReadOnlyError, match="remove_heating_system"):
        edit(_held(room)[0])
    edit(heater)
    assert _held(room)[0].to_dict() == before


def test_the_held_set_refuses_a_direct_add():
    room = _rooms("A")[0]
    with pytest.raises(ReadOnlyError, match=r"ph_hvac.add_heating_system\(device\)"):
        room.properties.ph_hvac.heating_systems.add(_heater())
    assert _held(room) == []


@every_type
@pytest.mark.parametrize("copier", [lambda s: s.duplicate(), copy.copy], ids=["duplicate", "copy"])
def test_a_copy_shares_nothing_with_a_held_system(system_class, copier):
    held = _every_setting_changed(system_class).as_read_only()
    copied = copier(held)

    assert type(copied) is system_class and copied.has_same_configuration(held) and copied is not held
    copied.user_data["nested"]["a"] = 2
    copied.percent_coverage = 0.1
    assert (held.user_data["nested"]["a"], held.percent_coverage) == (1, 0.6)


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
@pytest.mark.parametrize(
    "a, b, field",
    [
        ({"coverage": 0.6}, {"coverage": 0.4}, "percent_coverage"),
        (
            {"system_class": PhHeatingFossilBoiler, "fuel": fuels.OIL},
            {"system_class": PhHeatingFossilBoiler, "fuel": fuels.NATURAL_GAS},
            "fuel",
        ),
        ({"system_class": PhHeatingDistrict}, {"system_class": PhHeatingDirectElectric}, "type"),
    ],
)
def test_two_different_systems_under_one_identifier_are_refused_in_either_order(a, b, field, order):
    systems = [_heater(identifier="h-1", **a), _heater(identifier="h-1", **b)]
    model = _model([systems[order[0]]], [systems[order[1]]])

    with pytest.raises(ValueError, match="Two different Heating Systems.*" + field) as err:
        _systems(model)
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    with pytest.raises(ValueError, match=field):  # -- And on one HB Room, keeping the first
        model.rooms[0].properties.ph_hvac.add_heating_system(systems[order[1]])
    assert _held(model.rooms[0])[0].has_same_configuration(systems[order[0]])


def test_equal_systems_with_their_own_identifiers_stay_separate():
    heaters = [_heater(coverage=0.5) for _ in range(2)]

    assert [s.percent_coverage for s in _systems(_reload(_model(heaters, heaters[:1])))] == [0.5, 0.5]


def test_adding_a_system_again_changes_nothing_and_removing_it_stops_it_serving_that_hb_room_only():
    main, backup = _heater(coverage=0.6), _heater(coverage=0.4)
    model = _model([main], [main, backup])

    model.rooms[0].properties.ph_hvac.add_heating_system(main)
    assert sorted(s.percent_coverage for s in _systems(_reload(model))) == [0.4, 0.6]
    model.rooms[1].properties.ph_hvac.remove_heating_system(backup)
    assert [s.identifier for s in _systems(_reload(model))] == [main.identifier]
    model.rooms[0].properties.ph_hvac.clear_systems()
    assert _held(model.rooms[0]) == [] and len(_held(model.rooms[1])) == 1
    with pytest.raises(KeyError, match="does not serve HB Room 'A'"):
        model.rooms[0].properties.ph_hvac.remove_heating_system(main.identifier)


def test_none_adds_nothing_and_a_heat_pump_is_refused():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_heating_system(None)
    assert hvac.heating_systems == frozenset()

    for other in (PhHeatPumpAnnual(), PhSupportiveDevice()):
        with pytest.raises(TypeError, match="Expected a PhHeatingSystem"):
            hvac.add_heating_system(other)


# -----------------------------------------------------------------------------
# -- Copies of a building


@every_type
def test_a_prefix_makes_a_new_system_shared_by_the_copied_hb_rooms_and_a_blank_one_keeps_it(system_class):
    heater = _every_setting_changed(system_class)
    model = _model([heater], [heater])
    plain, prefixed = model.duplicate(), model.duplicate()
    for room in plain.rooms:
        room.add_prefix("")
    for room in prefixed.rooms:
        room.add_prefix("Bldg2")

    assert len(_systems(Model("site", model.rooms + plain.rooms))) == 1
    assert len(_systems(Model("site", model.rooms + prefixed.rooms))) == 2
    (new,) = _systems(_reload(prefixed))
    assert new.identifier != heater.identifier
    assert dict(new.to_dict(), identifier=None) == dict(heater.to_dict(), identifier=None)


def test_transforms_and_units_keep_the_systems():
    heater = _every_setting_changed(PhHeatingFossilBoiler)
    model = _model([heater], [heater])
    model.move(Vector3D(1, 2, 0))
    model.convert_to_units("Feet")

    (held,) = _systems(_reload(model))
    assert held.has_same_configuration(heater)


# -----------------------------------------------------------------------------
# -- HBJSON


def _v2_data():
    boiler = _heater(PhHeatingWoodBoiler, 0.6, "Boiler", "a-boiler", power_standard_run=40)
    electric = _heater(PhHeatingDirectElectric, 0.0, "Off", "b-electric")
    return _json(_model([boiler], [boiler, electric], [])), boiler, electric


def test_v2_writes_each_system_once_and_keeps_every_type_and_value():
    data, boiler, electric = _v2_data()

    assert [d["heating_type"] for d in _hvac(data)["heating_systems"]] == [
        "PhHeatingWoodBoiler",
        "PhHeatingDirectElectric",
    ]
    links = [_room_hvac(data, i)["heating_system_ids"] for i in range(3)]
    assert links == [["a-boiler"], ["a-boiler", "b-electric"], []]
    assert all("heating_systems" not in _room_hvac(data, i) for i in range(3))

    model = Model.from_dict(data)
    held = _held(model.rooms[1])
    assert held[0] is _held(model.rooms[0])[0] and held[0].has_same_configuration(boiler)
    assert held[1].has_same_configuration(electric)  # -- An explicit 0 coverage included
    assert _json(model) == data


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda d: _room_hvac(d, 0).pop("heating_system_ids"), "no 'heating_system_ids'"),
        (lambda d: _room_hvac(d, 0).update(heating_system_ids=["missing"]), "does not define"),
        (lambda d: _room_hvac(d, 0).update(heating_systems=[]), "must link to its Heating System by"),
        (lambda d: _room_hvac(d, 1).update(heating_system_ids=["a-boiler"]), "No HB Room uses Heating Systems"),
        (lambda d: _hvac(d)["heating_systems"][0].update(heating_type="Stove"), "Unknown HBPH-Heating"),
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
        for link in [k for k in _room_hvac(data, i) if k.endswith(("_id", "_ids")) and k != "heating_system_ids"]:
            del _room_hvac(data, i)[link]

    with pytest.raises(Exception, match="by 'heating_system_ids'"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_systems_and_refuses_a_detached_link():
    room = _model([_every_setting_changed(PhHeatingDistrict)]).rooms[0]
    assert _held(Room.from_dict(room.to_dict()))[0].has_same_configuration(_held(room)[0])

    hvac_dict = {"type": "RoomPhHvacPropertiesAbridged", "heating_system_ids": []}
    with pytest.raises(ValueError, match="Heating System reference needs its HB Model"):
        RoomPhHvacProperties.from_dict(hvac_dict, None)


@pytest.mark.parametrize("migrated", [True, False], ids=["v1", "registry 2 before heating moved"])
def test_embedded_copies_load_as_one_shared_system(migrated):
    data, boiler, _ = _v2_data()
    if migrated:
        data = as_v1(data)
    else:
        definitions = dict((d["identifier"], d) for d in _hvac(data).pop("heating_systems"))
        for i in range(3):
            rm_hvac = _room_hvac(data, i)
            ids = rm_hvac.pop("heating_system_ids")
            rm_hvac["heating_systems"] = [copy.deepcopy(definitions[k]) for k in ids]

    model = Model.from_dict(data)
    assert _held(model.rooms[0])[0].has_same_configuration(boiler)
    assert _held(model.rooms[1])[0] is _held(model.rooms[0])[0]
    assert _held(model.rooms[2]) == [] and len(_systems(model)) == 2


def test_v1_conflicting_copies_under_one_identifier_are_refused():
    heater = _heater()
    data = as_v1(_json(_model([heater], [heater])))
    _room_hvac(data, 1)["heating_systems"][0]["percent_coverage"] = 0.5

    with pytest.raises(Exception, match="percent_coverage"):
        Model.from_dict(data)


# -----------------------------------------------------------------------------
# -- Next to the other categories


def test_a_direct_room_load_replaces_the_systems_and_one_that_fails_changes_none():
    hvac = _rooms("A")[0].properties.ph_hvac
    pump = PhSupportiveDevice()
    pump.identifier = "e"
    hvac.add_supportive_device(pump)
    hvac.add_heating_system(_heater(identifier="e"))
    given = {"heating_systems": {"q": _heater(identifier="q")}}

    def held():
        return [d.identifier for systems in (hvac.heating_systems, hvac.supportive_devices) for d in systems]

    for broken in ({"heating_system_ids": ["q", "x"]}, {"supportive_device_ids": ["x"]}):
        with pytest.raises(ValueError, match="'x', which is not given"):
            hvac.apply_properties_from_dict(dict({"id_num": 0, "heating_system_ids": ["q"]}, **broken), given)
        assert held() == ["e", "e"]
    hvac.apply_properties_from_dict({"id_num": 0, "heating_system_ids": ["q"]}, given)
    assert held() == ["q"]


def test_heat_pumps_stay_embedded_beside_a_shared_heater_until_their_own_phase():
    heater, heat_pump = _heater(coverage=0.4), PhHeatPumpAnnual()
    heat_pump.percent_coverage = 0.6
    model = _model([heater], [heater])
    for room in model.rooms:
        room.properties.ph_hvac.add_heat_pump_system(heat_pump)

    data = _json(model)
    assert "heat_pump_systems" not in _hvac(data)
    assert [d["percent_coverage"] for d in _room_hvac(data, 0)["heat_pump_systems"]] == [0.6]
    for room in _reload(model).rooms:
        (held,) = room.properties.ph_hvac.heat_pump_systems
        assert (held.identifier, held.percent_coverage) == (heat_pump.identifier, 0.6)
        assert [s.percent_coverage for s in _held(room)] == [0.4]
