# -*- coding: utf-8 -*-
"""Shared collections v2 phase 10: all seven PH-HVAC categories together, the acceptance of issue #75.

https://github.com/PH-Tools/honeybee_ph/issues/75
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D

from honeybee_phhvac.heat_pumps import PhHeatPumpAnnual
from honeybee_phhvac.heating import PhHeatingFossilBoiler
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from honeybee_phhvac.properties.model import SHARED_SYSTEM_CATEGORIES
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from honeybee_phhvac.supportive_device import PhSupportiveDevice
from honeybee_phhvac.ventilation import ExhaustVentKitchenHood, PhVentilationSystem, Ventilator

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
    assert {k for k in model_hvac if k not in ("type", "registry_version")} == REGISTRIES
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
