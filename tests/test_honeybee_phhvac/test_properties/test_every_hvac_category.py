# -*- coding: utf-8 -*-
"""Shared collections v2 phases 10 and 11: every category together.

The seven PH-HVAC categories are the acceptance of issue #75. Phase 11 adds the three kept by the 'ph'
extension: Building Segments, Thermal Bridges and Foundations.
https://github.com/PH-Tools/honeybee_ph/issues/75, https://github.com/PH-Tools/honeybee_ph/issues/225
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.line import LineSegment3D
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_ph.foundations import PhSlabOnGrade
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
from honeybee_phhvac.heat_pumps import PhHeatPumpAnnual
from honeybee_phhvac.heating import PhHeatingFossilBoiler
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from honeybee_phhvac.properties.model import SHARED_SYSTEM_CATEGORIES
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from honeybee_phhvac.supportive_device import PhSupportiveDevice
from honeybee_phhvac.ventilation import ExhaustVentKitchenHood, PhVentilationSystem, Ventilator
from tests.test_honeybee_ph.test_thermal_bridge_collection import as_v1 as ph_as_v1

from ._v1_hbjson import as_v1

REGISTRIES = {
    "ventilation_systems",
    "heating_systems",
    "heat_pump_systems",
    "exhaust_vent_devices",
    "supportive_devices",
    "renewable_devices",
    "hot_water_systems",
}

# -- Heating coverage of the two categories that heat, which must not be mixed up
COVERAGE = {"heating_systems": 0.4, "heat_pump_systems": 0.6}


def _system_of(category):
    system = {
        "ventilation_systems": PhVentilationSystem,
        "heating_systems": PhHeatingFossilBoiler,
        "heat_pump_systems": PhHeatPumpAnnual,
        "exhaust_vent_devices": ExhaustVentKitchenHood,
        "supportive_devices": PhSupportiveDevice,
        "renewable_devices": PhPhotovoltaicDevice,
        "hot_water_systems": PhHotWaterSystem,
    }[category.registry_key]()
    system.display_name = category.kind
    if category.registry_key in COVERAGE:
        system.percent_coverage = COVERAGE[category.registry_key]
    if category.registry_key == "ventilation_systems":
        system.ventilation_unit = Ventilator()
    if category.registry_key == "hot_water_systems":
        system.add_heater(PhHvacHotWaterHeaterElectric())
    return system


def _serve(room, category, system):
    noun = category.registry_key[:-1]
    getattr(room.properties.ph_hvac, ("add_" if category.many else "set_") + noun)(system)


def _held(room, category):
    """The systems of one category serving an HB Room, as a list."""
    held = getattr(room.properties.ph_hvac, category.inline_key)
    return sorted(held) if category.many else [held] if held else []


@pytest.fixture
def three_rooms():
    """Two HB Rooms sharing one system of every category, and one served by none, all without PH Spaces."""
    rooms = [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate("ABC")]
    for category in SHARED_SYSTEM_CATEGORIES:
        system = _system_of(category).as_read_only()
        for room in rooms[:2]:
            _serve(room, category, system)
    return Model("every_category", rooms)


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def test_there_are_seven_categories_and_none_is_left_embedded(three_rooms):
    assert {c.registry_key for c in SHARED_SYSTEM_CATEGORIES} == REGISTRIES

    data = _json(three_rooms)
    model_hvac = data["properties"]["ph_hvac"]
    assert {k for k in model_hvac if k not in ("type", "format_version")} == REGISTRIES
    for i, room_data in enumerate(data["rooms"]):
        room_hvac = room_data["properties"]["ph_hvac"]
        links = {c.link_key for c in SHARED_SYSTEM_CATEGORIES}
        assert set(room_hvac) == links | {"type", "id_num"}
        for category in SHARED_SYSTEM_CATEGORIES:
            (definition,) = model_hvac[category.registry_key]  # -- Written once
            expected = [definition["identifier"]] if i < 2 else []
            assert room_hvac[category.link_key] == (expected if category.many else (expected or [None])[0])


@pytest.mark.parametrize("version", ["v2", "v1"])
def test_every_shared_system_reloads_as_one_shared_object_with_the_same_values(three_rooms, version):
    data = _json(three_rooms)
    loaded = Model.from_dict(as_v1(copy.deepcopy(data)) if version == "v1" else data)

    for category in SHARED_SYSTEM_CATEGORIES:
        a, b, c = [_held(room, category) for room in loaded.rooms]
        assert len(a) == 1 and a[0] is b[0] and c == [], category.kind
        assert a[0].is_read_only and a[0].has_same_configuration(_held(three_rooms.rooms[0], category)[0])
        assert len(getattr(loaded.properties.ph_hvac, category.registry_key)) == 1
        if category.registry_key in COVERAGE:
            assert [s.percent_coverage for s in a + b] == [COVERAGE[category.registry_key]] * 2
    assert _json(loaded) == data


@pytest.mark.parametrize("category", SHARED_SYSTEM_CATEGORIES, ids=lambda c: c.registry_key)
def test_a_v2_file_with_one_category_still_embedded_is_refused(three_rooms, category):
    data = _json(three_rooms)
    (definition,) = data["properties"]["ph_hvac"].pop(category.registry_key)
    for i, room_data in enumerate(data["rooms"]):
        room_hvac = room_data["properties"]["ph_hvac"]
        del room_hvac[category.link_key]
        held = [definition] if i < 2 else []
        room_hvac[category.inline_key] = held if category.many else (held or [None])[0]

    with pytest.raises(Exception, match="must link to its {}".format(category.kind)):
        Model.from_dict(data)


def test_a_standalone_hb_room_stays_complete(three_rooms):
    room = three_rooms.rooms[0]
    loaded = Room.from_dict(json.loads(json.dumps(room.to_dict())))

    for category in SHARED_SYSTEM_CATEGORIES:
        (held,) = _held(loaded, category)
        assert held.has_same_configuration(_held(room, category)[0]), category.kind


def test_an_hb_room_without_the_extension_keeps_every_other_rooms_systems_in_place(three_rooms):
    data = _json(three_rooms)
    extension_free = data["rooms"][0]["properties"]
    del extension_free["ph_hvac"]

    loaded = Model.from_dict(data)
    for category in SHARED_SYSTEM_CATEGORIES:
        assert [len(_held(room, category)) for room in loaded.rooms] == [0, 1, 0], category.kind


def test_one_prefix_makes_new_systems_of_every_category_shared_by_the_copies(three_rooms):
    copied = three_rooms.duplicate()
    for room in copied.rooms:
        room.add_prefix("Bldg2")

    site = Model("site", three_rooms.rooms + copied.rooms)
    for category in SHARED_SYSTEM_CATEGORIES:
        a, b, _ = [_held(room, category) for room in copied.rooms]
        assert a[0].identifier == b[0].identifier
        assert len(getattr(site.properties.ph_hvac, category.registry_key)) == 2, category.kind


# -----------------------------------------------------------------------------
# -- With the three categories of the 'ph' extension


def _bridge(identifier, y, quantity=1.0):
    run = PhThermalBridge(identifier, LineSegment3D(Point3D(0, y, 0), Vector3D(3, 0, 0)))
    run.quantity = quantity
    return run


@pytest.fixture
def ten_categories(three_rooms):
    """The three HB Rooms in one Building Segment, sharing one run. B adds a second run and carries a Foundation."""
    segment = BldgSegment()
    segment.display_name = "Tower"
    segment = segment.as_read_only()
    everywhere = ThermalBridgeCollection([_bridge("sill", 0)])
    for room in three_rooms.rooms:
        room.properties.ph.ph_bldg_segment = segment
        room.properties.ph.thermal_bridges = everywhere
    b = three_rooms.rooms[1].properties.ph
    b.thermal_bridges = everywhere.with_added([_bridge("parapet", 1, quantity=3.0)])
    slab = PhSlabOnGrade()
    slab.identifier = "slab"
    b.add_foundation(slab)
    return three_rooms


def _check_ten(model):
    a, b, c = [room.properties.ph for room in model.rooms]
    assert a.ph_bldg_segment is b.ph_bldg_segment is c.ph_bldg_segment and a.ph_bldg_segment.is_read_only
    assert [sorted(p.thermal_bridges) for p in (a, b, c)] == [["sill"], ["parapet", "sill"], ["sill"]]
    assert a.thermal_bridges is c.thermal_bridges
    assert b.thermal_bridges["parapet"].quantity == 3.0
    assert [[f.identifier for f in p.ph_foundations] for p in (a, b, c)] == [[], ["slab"], []]
    for category in SHARED_SYSTEM_CATEGORIES:
        held = [_held(room, category) for room in model.rooms]
        assert held[0][0] is held[1][0] and held[2] == [], category.kind


def test_all_ten_categories_are_written_once_and_reload_shared(ten_categories):
    _check_ten(ten_categories)
    data = _json(ten_categories)
    ph = data["properties"]["ph"]
    written = {
        k: len(ph[k]) for k in ("building_segments", "thermal_bridges", "thermal_bridge_collections", "foundations")
    }
    assert written == {"building_segments": 1, "thermal_bridges": 2, "thermal_bridge_collections": 2, "foundations": 1}
    assert {k: len(data["properties"]["ph_hvac"][k]) for k in REGISTRIES} == dict.fromkeys(REGISTRIES, 1)

    loaded = Model.from_dict(copy.deepcopy(data))
    _check_ten(loaded)
    assert _json(loaded) == data
    _check_ten(Model.from_dict(_json(loaded.duplicate())))


def test_all_ten_categories_load_from_a_v1_file(ten_categories):
    # -- v1 kept runs on the Building Segment, so there both of them belong to every HB Room
    b = ten_categories.rooms[1].properties.ph
    for room in ten_categories.rooms:
        room.properties.ph.thermal_bridges = b.thermal_bridges
    data = _json(ten_categories)

    loaded = Model.from_dict(ph_as_v1(as_v1(copy.deepcopy(data))))
    assert _json(loaded) == data


@pytest.mark.parametrize("kept", [["ph"], ["ph_hvac"], []])
def test_a_file_without_an_extension_keeps_the_other_one(ten_categories, kept):
    """As written by a host without that extension, or by one that left it out with 'included_prop'."""
    source = [room.properties for room in ten_categories.rooms]
    data = json.loads(json.dumps(ten_categories.to_dict(included_prop=["energy"] + kept)))
    assert {"ph", "ph_hvac"} & set(data["properties"]) == set(kept)

    rooms = [room.properties for room in Model.from_dict(data).rooms]
    a, b, c = [room.ph for room in rooms]
    if "ph" in kept:
        assert a.ph_bldg_segment is b.ph_bldg_segment is c.ph_bldg_segment
        assert a.ph_bldg_segment.identifier == source[0].ph.ph_bldg_segment.identifier
        assert [sorted(p.thermal_bridges) for p in (a, b, c)] == [sorted(p.ph.thermal_bridges) for p in source]
        assert a.thermal_bridges is c.thermal_bridges
        assert [[f.identifier for f in p.ph_foundations] for p in (a, b, c)] == [[], ["slab"], []]
    else:  # -- No Building Segment in the file: each HB Room keeps its own default one, as in v1
        assert len({p.ph_bldg_segment.identifier for p in (a, b, c)}) == 3
        assert all(len(p.thermal_bridges) == 0 and p.ph_foundations == [] for p in (a, b, c))
    for category in SHARED_SYSTEM_CATEGORIES:
        held = [_held(room.host, category) for room in rooms]
        if "ph_hvac" in kept:
            assert held[0][0] is held[1][0] and held[2] == [], category.kind
            assert held[0][0].identifier == _held(source[0].host, category)[0].identifier
        else:
            assert held == [[], [], []], category.kind
