# -*- coding: utf-8 -*-
"""Shared collections v2 phase 10: each Heat Pump System, with its Cooling Params, is one read-only installation shared
by the HB Rooms it serves.

The store and identity rules are the ones the other devices use (test_heating_sharing.py). Heat pumps
add nested settings: the Cooling Params, whose random identifiers are no part of the heat pump's identity.
https://github.com/PH-Tools/honeybee_ph/issues/223
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.heat_pumps import (
    PhHeatPumpAnnual,
    PhHeatPumpCoolingParams,
    PhHeatPumpCoolingParams_Recirculation,
    PhHeatPumpRatedMonthly,
    PhHeatPumpSystemBuilder,
)
from honeybee_phhvac.heating import PhHeatingDirectElectric
from honeybee_phhvac.properties.room import RoomPhHvacProperties

from ._v1_hbjson import as_v1

MODES = ("ventilation", "recirculation", "dehumidification", "panel")
every_type = pytest.mark.parametrize("system_class", [PhHeatPumpAnnual, PhHeatPumpRatedMonthly])


def _heat_pump(system_class=PhHeatPumpAnnual, name="Heat pump", identifier=None, **settings):
    system = system_class()
    if identifier:
        system.identifier = identifier
    system.display_name = name
    for key, value in settings.items():
        assert hasattr(system, key), key
        setattr(system, key, value)
    return system


def _every_setting_changed(system_class):
    """A heat pump whose every setting, nested ones included, differs from its default. Explicit zeros included."""
    system = _heat_pump(system_class, percent_coverage=0.6, user_data={"nested": {"a": 1}})
    objects = [system, system.cooling_params] + [getattr(system.cooling_params, m) for m in MODES]
    for i, obj in enumerate(objects):
        for key, value in vars(obj).items():
            if key in ("_identifier", "_display_name", "user_data", "heat_pump_class_name") or hasattr(
                value, "to_dict"
            ):
                continue
            if isinstance(value, bool):
                setattr(obj, key, not value)
            elif key.startswith(("ambient_temp_1", "min_coil_temp")):
                setattr(obj, key, 0)
            elif obj is not system or key != "percent_coverage":
                setattr(obj, key, 0.25 if key == "percent_coverage" else value + i + 1)
    for mode in MODES:
        getattr(system.cooling_params, mode).user_data = {"mode": {"name": mode}}
    return system


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _held(room):
    return sorted(room.properties.ph_hvac.heat_pump_systems)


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
            room.properties.ph_hvac.add_heat_pump_system(shared.setdefault(id(system), system.as_read_only()))
    return Model("m", rooms)


def _systems(model):
    return model.properties.ph_hvac.heat_pump_systems


def _hvac(data):
    return data["properties"]["ph_hvac"]


def _room_hvac(data, i):
    return data["rooms"][i]["properties"]["ph_hvac"]


# -----------------------------------------------------------------------------
# -- Sharing, protection and identity


@every_type
def test_one_heat_pump_on_one_or_five_hb_rooms_is_one_installation_with_every_setting_kept(system_class):
    heat_pump = _every_setting_changed(system_class)
    for n in (1, 5):
        model = _model(*([heat_pump] for _ in range(n)))
        for m in (model, model.duplicate(), copy.deepcopy(model), _reload(model)):
            (held,) = _systems(m)
            assert type(held) is system_class and held.to_dict() == heat_pump.to_dict()
            assert held.is_read_only and all(_held(r)[0] is held for r in m.rooms)


@pytest.mark.parametrize(
    "edit",
    [
        lambda s: setattr(s, "percent_coverage", 0.1),
        lambda s: s.user_data.update({"k": 1}),
        lambda s: setattr(s, "cooling_params", PhHeatPumpCoolingParams()),
        lambda s: setattr(s.cooling_params, "percent_coverage", 0.1),
        lambda s: setattr(s.cooling_params, "panel", s.cooling_params.panel.duplicate()),
        lambda s: setattr(s.cooling_params.recirculation, "capacity", 3.0),
        lambda s: s.cooling_params.panel.user_data.update({"k": 1}),
    ],
    ids=["coverage", "user_data", "params", "cooling coverage", "mode", "mode setting", "mode user_data"],
)
@every_type
def test_a_held_heat_pump_refuses_every_in_place_edit_and_the_input_stays_editable(system_class, edit):
    heat_pump, room = _heat_pump(system_class), _rooms("A")[0]
    room.properties.ph_hvac.add_heat_pump_system(heat_pump)
    before = _held(room)[0].to_dict()

    with pytest.raises(ReadOnlyError, match="remove_heat_pump_system"):
        edit(_held(room)[0])
    edit(heat_pump)
    assert _held(room)[0].to_dict() == before


def test_the_held_set_refuses_a_direct_add():
    room = _rooms("A")[0]
    with pytest.raises(ReadOnlyError, match=r"ph_hvac.add_heat_pump_system\(device\)"):
        room.properties.ph_hvac.heat_pump_systems.add(_heat_pump())
    assert _held(room) == []


@every_type
@pytest.mark.parametrize("copier", [lambda s: s.duplicate(), copy.copy], ids=["duplicate", "copy"])
def test_a_copy_shares_nothing_with_a_held_heat_pump(system_class, copier):
    """v1 copies shared one 'user_data' dict, on the heat pump and on each cooling mode."""
    held = _every_setting_changed(system_class).as_read_only()
    before = json.dumps(held.to_dict(), sort_keys=True)
    copied = copier(held)

    assert type(copied) is system_class and copied.to_dict() == held.to_dict()
    copied.user_data["nested"]["a"] = 2
    copied.cooling_params.percent_coverage = 0.9
    for mode in MODES:
        getattr(copied.cooling_params, mode).annual_COP = 9.0
        getattr(copied.cooling_params, mode).user_data["mode"]["name"] = "edited"
    assert json.dumps(held.to_dict(), sort_keys=True) == before


@every_type
def test_a_heat_pump_remade_with_the_same_settings_is_the_same_installation(system_class):
    """A recompute gives each cooling mode a new random identifier. That is no conflict."""
    first, second = [_heat_pump(system_class, identifier="hp-1") for _ in range(2)]
    assert first.cooling_params.panel.identifier != second.cooling_params.panel.identifier

    assert first.has_same_configuration(second)
    model = _model([first], [second])
    assert len(_systems(model)) == 1 and len(_systems(_reload(model))) == 1


def _with_cooling(mode, **settings):
    heat_pump = _heat_pump(identifier="hp-1")
    params = getattr(heat_pump.cooling_params, mode)
    for key, value in settings.items():
        setattr(params, key, value)
    return heat_pump


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
@pytest.mark.parametrize(
    "a, b, field",
    [
        (_heat_pump(identifier="hp-1"), _heat_pump(identifier="hp-1", percent_coverage=0.4), "percent_coverage"),
        (_heat_pump(identifier="hp-1"), _heat_pump(identifier="hp-1", annual_COP=3.1), "annual_COP"),
        (_heat_pump(identifier="hp-1"), _heat_pump(PhHeatPumpRatedMonthly, identifier="hp-1"), "type"),
        (_with_cooling("panel"), _with_cooling("panel", used=True), "cooling_params"),
        (_with_cooling("recirculation"), _with_cooling("recirculation", capacity=11), "cooling_params"),
        (_with_cooling("ventilation"), _with_cooling("ventilation", display_name="Named"), "cooling_params"),
        (_with_cooling("panel"), _with_cooling("panel", user_data={"k": 1}), "cooling_params"),
    ],
    ids=["coverage", "COP", "type", "mode used", "mode setting", "mode name", "mode user_data"],
)
def test_two_different_heat_pumps_under_one_identifier_are_refused_in_either_order(a, b, field, order):
    systems = [a, b]
    model = _model([systems[order[0]]], [systems[order[1]]])

    with pytest.raises(ValueError, match="Two different Heat Pump Systems.*" + field) as err:
        _systems(model)
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    with pytest.raises(ValueError, match=field):  # -- And on one HB Room, keeping the first
        model.rooms[0].properties.ph_hvac.add_heat_pump_system(systems[order[1]])
    assert _held(model.rooms[0])[0].has_same_configuration(systems[order[0]])


def test_swapped_performance_points_are_a_different_heat_pump():
    a = _heat_pump(PhHeatPumpRatedMonthly, identifier="hp-1", monthly_COPS=[2.0, 4.0], monthly_temps=[-8, 8])
    b = _heat_pump(PhHeatPumpRatedMonthly, identifier="hp-1", monthly_COPS=[4.0, 2.0], monthly_temps=[-8, 8])

    with pytest.raises(ValueError, match="COP_1, COP_2"):
        _systems(_model([a], [b]))


def test_heat_pumps_that_share_a_name_and_settings_but_not_an_identifier_stay_two():
    pumps = [_heat_pump(name="Same") for _ in range(2)]

    assert [s.display_name for s in _systems(_reload(_model(pumps, pumps[:1])))] == ["Same", "Same"]


def test_removing_a_heat_pump_stops_it_serving_that_hb_room_only():
    main, backup = _heat_pump(percent_coverage=0.6), _heat_pump(percent_coverage=0.4)
    model = _model([main], [main, backup])

    model.rooms[1].properties.ph_hvac.remove_heat_pump_system(backup)
    assert [s.identifier for s in _systems(_reload(model))] == [main.identifier]
    model.rooms[0].properties.ph_hvac.clear_systems()
    assert _held(model.rooms[0]) == [] and len(_held(model.rooms[1])) == 1
    with pytest.raises(KeyError, match="does not serve HB Room 'A'"):
        model.rooms[0].properties.ph_hvac.remove_heat_pump_system(main.identifier)


def test_none_adds_nothing_and_anything_but_a_heat_pump_is_refused():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_heat_pump_system(None)
    assert hvac.heat_pump_systems == frozenset()

    for other in (PhHeatingDirectElectric(), PhHeatPumpCoolingParams_Recirculation()):
        with pytest.raises(TypeError, match="Expected a PhHeatPumpSystem"):
            hvac.add_heat_pump_system(other)


# -----------------------------------------------------------------------------
# -- Copies of a building


@every_type
def test_a_prefix_makes_a_new_heat_pump_shared_by_the_copied_hb_rooms_and_a_blank_one_keeps_it(system_class):
    heat_pump = _every_setting_changed(system_class)
    model = _model([heat_pump], [heat_pump])
    plain, prefixed = model.duplicate(), model.duplicate()
    for room in plain.rooms:
        room.add_prefix("")
    for room in prefixed.rooms:
        room.add_prefix("Bldg2")

    assert len(_systems(Model("site", model.rooms + plain.rooms))) == 1
    assert len(_systems(Model("site", model.rooms + prefixed.rooms))) == 2
    (new,) = _systems(_reload(prefixed))
    assert new.identifier != heat_pump.identifier
    assert dict(new.to_dict(), identifier=None) == dict(heat_pump.to_dict(), identifier=None)


def test_transforms_and_units_keep_the_heat_pumps():
    heat_pump = _every_setting_changed(PhHeatPumpRatedMonthly)
    model = _model([heat_pump], [heat_pump])
    model.move(Vector3D(1, 2, 0))
    model.convert_to_units("Feet")

    (held,) = _systems(_reload(model))
    assert held.to_dict() == heat_pump.to_dict()


# -----------------------------------------------------------------------------
# -- HBJSON


def _v2_data():
    annual = _every_setting_changed(PhHeatPumpAnnual)
    annual.identifier = "a-annual"
    monthly = _heat_pump(PhHeatPumpRatedMonthly, identifier="b-monthly", percent_coverage=0.0, monthly_temps=[0, 8])
    return _json(_model([annual], [annual, monthly], [])), annual, monthly


def test_v2_writes_each_heat_pump_once_and_keeps_every_type_and_value():
    data, annual, monthly = _v2_data()

    assert [d["heat_pump_class_name"] for d in _hvac(data)["heat_pump_systems"]] == [
        "PhHeatPumpAnnual",
        "PhHeatPumpRatedMonthly",
    ]
    links = [_room_hvac(data, i)["heat_pump_system_ids"] for i in range(3)]
    assert links == [["a-annual"], ["a-annual", "b-monthly"], []]
    assert all("heat_pump_systems" not in _room_hvac(data, i) for i in range(3))

    model = Model.from_dict(data)
    held = _held(model.rooms[1])
    assert held[0] is _held(model.rooms[0])[0] and held[0].to_dict() == annual.to_dict()
    assert held[1].to_dict() == monthly.to_dict()  # -- Explicit 0 coverage and 0 deg C included
    assert _json(model) == data


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda d: _room_hvac(d, 0).pop("heat_pump_system_ids"), "no 'heat_pump_system_ids'"),
        (lambda d: _room_hvac(d, 0).update(heat_pump_system_ids=["missing"]), "does not define"),
        (lambda d: _room_hvac(d, 0).update(heat_pump_systems=[]), "must link to its Heat Pump System by"),
        (lambda d: _room_hvac(d, 1).update(heat_pump_system_ids=["a-annual"]), "No HB Room uses Heat Pump Systems"),
        (lambda d: _hvac(d)["heat_pump_systems"][0].update(heat_pump_class_name="Fridge"), "Unknown HBPH-Heat-pump"),
        (
            lambda d: _hvac(d)["heat_pump_systems"][0].update(heat_pump_class_name="PhHeatPumpCombined"),
            "Combined Heat Pumps are not yet supported",
        ),
    ],
    ids=["missing link", "dangling", "inline in v2", "unused", "unknown type", "combined"],
)
def test_the_v2_reader_refuses_broken_links_and_unsupported_types(edit, message):
    data = _v2_data()[0]
    edit(data)

    with pytest.raises(Exception, match=message):  # -- Honeybee re-raises as Exception
        Model.from_dict(data)


def test_a_combined_heat_pump_stays_an_explicit_failure():
    combined = dict(_heat_pump().to_dict(), heat_pump_class_name="PhHeatPumpCombined")
    with pytest.raises(NotImplementedError, match="not yet supported"):
        PhHeatPumpSystemBuilder.from_dict(combined)


def test_a_link_whose_model_extension_is_missing_is_refused():
    data = _v2_data()[0]
    del data["properties"]["ph_hvac"]
    for i in range(3):
        for link in [k for k in _room_hvac(data, i) if k.endswith(("_id", "_ids")) and k != "heat_pump_system_ids"]:
            del _room_hvac(data, i)[link]

    with pytest.raises(Exception, match="by 'heat_pump_system_ids'"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_heat_pumps_and_refuses_a_detached_link():
    room = _model([_every_setting_changed(PhHeatPumpRatedMonthly)]).rooms[0]
    assert _held(Room.from_dict(room.to_dict()))[0].to_dict() == _held(room)[0].to_dict()

    hvac_dict = {"type": "RoomPhHvacPropertiesAbridged", "heat_pump_system_ids": []}
    with pytest.raises(ValueError, match="Heat Pump System reference needs its HB Model"):
        RoomPhHvacProperties.from_dict(hvac_dict, None)


@pytest.mark.parametrize("migrated", [True, False], ids=["v1", "registry 2 before heat pumps moved"])
def test_embedded_copies_load_as_one_shared_heat_pump(migrated):
    data, annual, _ = _v2_data()
    if migrated:
        data = as_v1(data)
    else:
        definitions = dict((d["identifier"], d) for d in _hvac(data).pop("heat_pump_systems"))
        for i in range(3):
            rm_hvac = _room_hvac(data, i)
            ids = rm_hvac.pop("heat_pump_system_ids")
            rm_hvac["heat_pump_systems"] = [copy.deepcopy(definitions[k]) for k in ids]

    model = Model.from_dict(data)
    assert _held(model.rooms[0])[0].to_dict() == annual.to_dict()
    assert _held(model.rooms[1])[0] is _held(model.rooms[0])[0]
    assert _held(model.rooms[2]) == [] and len(_systems(model)) == 2


def test_v1_copies_with_different_cooling_under_one_identifier_are_refused():
    """v1 kept the copy of whichever HB Room it read last."""
    heat_pump = _heat_pump()
    data = as_v1(_json(_model([heat_pump], [heat_pump])))
    _room_hvac(data, 1)["heat_pump_systems"][0]["cooling_params"]["recirculation"]["annual_COP"] = 5.5

    with pytest.raises(Exception, match="cooling_params"):
        Model.from_dict(data)
