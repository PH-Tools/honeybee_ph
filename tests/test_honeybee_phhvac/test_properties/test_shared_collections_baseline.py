# -*- coding: utf-8 -*-
"""v1 failures that shared collections v2 must fix, recorded before any change.

Each test raises ``KnownV1Failure`` only when it observes the exact v1 defect,
then asserts the intended v2 behavior. The marker ``xfail(strict=True,
raises=KnownV1Failure)`` names the phase that owns the fix. Any other failure
fails the run, and when the phase lands the test passes, strict xfail fails
the run, and the phase removes the marker.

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


class KnownV1Failure(Exception):
    """The test observed the documented v1 defect, and nothing else."""


def _three_rooms():
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate("ABC")]


def _reload(model):
    data = json.loads(json.dumps(model.to_dict()))
    return data, Model.from_dict(data)


def _check_written_once(data, rooms_reloaded, registry, reference, inline, system):
    """Assert one Model definition, a reference on each HB Room and one shared object after reload."""
    model_hvac = data["properties"]["ph_hvac"]
    room_hvac = [r["properties"]["ph_hvac"] for r in data["rooms"]]
    if registry not in model_hvac and all(r[inline]["identifier"] == system.identifier for r in room_hvac):
        raise KnownV1Failure("No Model '{}'; every HB Room writes a full '{}'.".format(registry, inline))

    assert [d["identifier"] for d in model_hvac[registry]] == [system.identifier]
    assert [r.get(reference) for r in room_hvac] == [system.identifier] * 3
    assert all(r.get(inline) is None for r in room_hvac)
    loaded = [getattr(r.properties.ph_hvac, inline) for r in rooms_reloaded]
    assert loaded[0] is not None and loaded[0].identifier == system.identifier
    assert all(other is loaded[0] for other in loaded)
    return loaded[0]


@pytest.mark.xfail(
    strict=True,
    raises=KnownV1Failure,
    reason="v1: every HB Room writes its own full Ventilation System (HB #75). Fixed in phase 04.",
)
def test_shared_ventilation_system_is_written_once_and_reloads_as_one_object():
    system = PhVentilationSystem()
    rooms = _three_rooms()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(system)

    data, reloaded = _reload(Model("baseline", rooms))

    loaded = _check_written_once(
        data, reloaded.rooms, "ventilation_systems", "ventilation_system_id", "ventilation_system", system
    )
    assert isinstance(loaded, PhVentilationSystem)


@pytest.mark.xfail(
    strict=True,
    raises=KnownV1Failure,
    reason="v1: every HB Room writes its own full Hot Water System (HB #75). Fixed in phase 05.",
)
def test_shared_hot_water_system_is_written_once_and_reloads_as_one_object():
    system = PhHotWaterSystem()
    system.number_tap_points = 4
    rooms = _three_rooms()
    for room in rooms:
        room.properties.ph_hvac.set_hot_water_system(system)

    data, reloaded = _reload(Model("baseline", rooms))

    loaded = _check_written_once(
        data, reloaded.rooms, "hot_water_systems", "hot_water_system_id", "hot_water_system", system
    )
    assert loaded.number_tap_points == 4


@pytest.mark.xfail(
    strict=True,
    raises=KnownV1Failure,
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
    if copied.identifier != system.identifier and copied_heater is source_heater:
        raise KnownV1Failure("The copy has a new system ID and shares the source heater object.")

    assert copied.identifier == system.identifier
    assert copied_heater.identifier == source_heater.identifier
    assert copied_heater is not source_heater
