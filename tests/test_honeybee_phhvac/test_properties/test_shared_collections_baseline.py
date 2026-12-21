# -*- coding: utf-8 -*-
"""v1 failures that shared collections v2 must fix, recorded before any change.

Each test states the intended v2 behavior and is marked ``xfail(strict=True)``
against the phase that owns the fix. When that phase lands, the test passes,
strict xfail fails the run, and the phase removes the marker.

Umbrella: https://github.com/PH-Tools/honeybee_ph/issues/199
"""

import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D

from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from honeybee_phhvac.ventilation import PhVentilationSystem


def _three_rooms():
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate("ABC")]


def _reload(model):
    data = json.loads(json.dumps(model.to_dict()))
    return data, Model.from_dict(data)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="v1: every HB Room writes its own full Ventilation System (HB #75). Fixed in phase 04.",
)
def test_shared_ventilation_system_is_written_once_and_reloads_as_one_object():
    system = PhVentilationSystem()
    rooms = _three_rooms()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(system)

    data, reloaded = _reload(Model("baseline", rooms))

    assert [d["identifier"] for d in data["properties"]["ph_hvac"].get("ventilation_systems", [])] == [
        system.identifier
    ]
    assert all(r["properties"]["ph_hvac"]["ventilation_system_id"] == system.identifier for r in data["rooms"])
    first, *others = [r.properties.ph_hvac.ventilation_system for r in reloaded.rooms]
    assert all(other is first for other in others)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="v1: every HB Room writes its own full Hot Water System (HB #75). Fixed in phase 05.",
)
def test_shared_hot_water_system_is_written_once_and_reloads_as_one_object():
    system = PhHotWaterSystem()
    system.number_tap_points = 4
    rooms = _three_rooms()
    for room in rooms:
        room.properties.ph_hvac.set_hot_water_system(system)

    data, reloaded = _reload(Model("baseline", rooms))

    assert [d["identifier"] for d in data["properties"]["ph_hvac"].get("hot_water_systems", [])] == [system.identifier]
    first, *others = [r.properties.ph_hvac.hot_water_system for r in reloaded.rooms]
    assert all(other is first for other in others)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="v1: copying a Hot Water System mints a new ID and aliases its heater. Fixed in phase 05.",
)
def test_room_duplicate_keeps_hot_water_identity_and_isolates_children():
    system = PhHotWaterSystem()
    system.add_heater(PhHvacHotWaterHeaterElectric())
    room = Room.from_box("A", 4, 4, 3)
    room.properties.ph_hvac.set_hot_water_system(system)

    copied = room.duplicate().properties.ph_hvac.hot_water_system

    (source_heater,) = system.heaters
    (copied_heater,) = copied.heaters
    assert copied.identifier == system.identifier
    assert copied_heater.identifier == source_heater.identifier
    assert copied_heater is not source_heater
