# -*- coding: utf-8 -*-
"""Measure shared-resource cost for the shared collections v2 refactor.

Synthetic Models, built from scratch on every run:

* ``thermal_bridges``: 315 HB Rooms in one Building Segment sharing 113 runs.
* ``no_thermal_bridges``: the same 315 HB Rooms with no runs, as a control.
* ``hvac``: 100 HB Rooms sharing one each of the seven PH-HVAC categories.
* ``spaces``: the ``thermal_bridges`` Model with two Spaces per HB Room (every
  third floor segment has a hole) and 2,000 context Shades.

For each, the script times build, serialization, JSON reload, duplicate, a
10 m move and writing the moved copy, and reports raw and gzip HBJSON size,
peak traced memory and the number of Thermal Bridge moves. The Thermal Bridge
and Spaces cases also time reading the same Model as a v1 file, and copying it
one HB Room at a time as the Grasshopper HB Move component does (duplicate,
move, prefix), then writing the result. The Spaces case also times a chain of
12 duplicates, as a canvas of Honeybee-PH components makes, and loading,
duplicating and writing a Model whose Space volume faces nothing reads.
Run it with the repository interpreter from the repository root:

    .venv/bin/python scripts/shared_collections_benchmark.py

Results print as JSON. Record them in the planning document or issue of the
work they measure, not here. Timings vary by machine; compare runs on the same
machine only.

Umbrella: https://github.com/PH-Tools/honeybee_ph/issues/199
"""

from __future__ import annotations

import gc
import gzip
import json
import platform
import sys
import time
import tracemalloc
from typing import Callable

from honeybee.model import Model
from honeybee.room import Room
from honeybee.shade import Shade
from ladybug_geometry.geometry3d.face import Face3D
from ladybug_geometry.geometry3d.line import LineSegment3D
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
from ladybug_geometry.geometry3d.polyface import Polyface3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_ph.space import Space, SpaceFloor, SpaceFloorSegment, SpaceVolume
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
from honeybee_phhvac.heat_pumps import PhHeatPumpAnnual
from honeybee_phhvac.heating import PhHeatingDirectElectric
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric, PhHvacHotWaterTank
from honeybee_phhvac.hot_water_piping import PhHvacPipeElement, PhHvacPipeSegment, PhHvacPipeTrunk
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from honeybee_phhvac.supportive_device import PhSupportiveDevice
from honeybee_phhvac.ventilation import ExhaustVentDryer, PhVentilationSystem


def _rooms(count: int) -> list[Room]:
    """Return a grid of 4 m boxes, 20 per row."""
    return [
        Room.from_box("R{}".format(i), 4, 4, 3, origin=Point3D(5 * (i % 20), 5 * (i // 20), 0)) for i in range(count)
    ]


def thermal_bridge_model(run_count: int = 113) -> Model:
    """315 HB Rooms, one Building Segment, all sharing one collection of 3 m runs."""
    runs = []
    for i in range(run_count):
        run = PhThermalBridge("TB{}".format(i), LineSegment3D.from_end_points(Point3D(0, i, 0), Point3D(3, i, 0)))
        run.psi_value = 0.10
        runs.append(run)
    collection = ThermalBridgeCollection(runs)
    segment = BldgSegment().as_read_only()  # -- One read-only segment shared by every HB Room, as Bldg Segment makes
    rooms = _rooms(315)
    for room in rooms:
        room.properties.ph.ph_bldg_segment = segment
        room.properties.ph.thermal_bridges = collection
    return Model("thermal_bridges", rooms)


def as_v1(data: dict) -> dict:
    """Rewrite a v2 Model dict as Honeybee-PH 1.x stored it: runs on the segment."""
    ph = data["properties"]["ph"]
    runs = {d["identifier"]: d for d in ph.pop("thermal_bridges")}
    del ph["thermal_bridge_collections"], ph["format_version"], ph["foundations"]  # -- This Model has no Foundations
    ph["bldg_segments"] = ph.pop("building_segments")
    for segment in ph["bldg_segments"]:
        segment["thermal_bridges"] = runs
    for room in data["rooms"]:
        del room["properties"]["ph"]["thermal_bridge_collection_id"], room["properties"]["ph"]["ph_foundation_ids"]
    return data


def copy_room_by_room(model: Model) -> Model:
    """Copy each HB Room as the HB Move component does: duplicate, move, then prefix."""
    rooms = []
    for room in model.rooms:
        new_room = room.duplicate()
        new_room.move(Vector3D(100, 0, 0))
        new_room.add_prefix("B")
        rooms.append(new_room)
    return Model("copied", rooms)


def _space(name: str, x: float, y: float, hole: bool) -> Space:
    """A 2 x 4 m Space, 2.5 m high, at (x, y). A hole leaves out a 0.5 m square shaft."""
    boundary = [Point3D(x, y, 0), Point3D(x + 2, y, 0), Point3D(x + 2, y + 4, 0), Point3D(x, y + 4, 0)]
    holes = [
        [
            Point3D(x + 0.75, y + 1.75, 0),
            Point3D(x + 0.75, y + 2.25, 0),
            Point3D(x + 1.25, y + 2.25, 0),
            Point3D(x + 1.25, y + 1.75, 0),
        ]
    ]
    face = Face3D(boundary, holes=holes if hole else None)
    segment = SpaceFloorSegment()
    segment.geometry = face
    segment.reference_point = Point3D(x + 0.25, y + 0.25, 0)
    floor = SpaceFloor()
    floor.geometry = face
    floor.add_floor_segment(segment)
    volume = SpaceVolume()
    volume.avg_ceiling_height = 2.5
    volume.floor = floor
    volume.geometry = list(Polyface3D.from_offset_face(face, 2.5).faces)
    new_space = Space()
    new_space.name = name
    new_space.add_new_volumes([volume])
    return new_space


def spaces_model(shade_count: int = 2000) -> Model:
    """The Thermal Bridge Model with two Spaces per HB Room and a grid of context Shades."""
    model = thermal_bridge_model()
    for i, room in enumerate(model.rooms):
        origin = room.geometry.min
        for j in range(2):
            room.properties.ph.add_new_space(
                _space("S{}_{}".format(i, j), origin.x + 2 * j, origin.y, (2 * i + j) % 3 == 0)
            )
    model.add_shades(
        [
            Shade.from_vertices(
                "Context{}".format(i),
                [
                    Point3D(5 * (i % 50), -20 - 5 * (i // 50), 0),
                    Point3D(5 * (i % 50) + 4, -20 - 5 * (i // 50), 0),
                    Point3D(5 * (i % 50) + 4, -20 - 5 * (i // 50), 6),
                    Point3D(5 * (i % 50), -20 - 5 * (i // 50), 6),
                ],
            )
            for i in range(shade_count)
        ]
    )
    return model


def duplicate_chain(model: Model, links: int = 12) -> Model:
    """Duplicate the Model again and again, as a row of Honeybee-PH components does."""
    for _ in range(links):
        model = model.duplicate()
    return model


def hvac_model() -> Model:
    """100 HB Rooms sharing one each of the seven PH-HVAC categories."""
    ventilation = PhVentilationSystem()
    heating = PhHeatingDirectElectric()
    heat_pump = PhHeatPumpAnnual()
    supportive = PhSupportiveDevice()
    dryer = ExhaustVentDryer()
    pv = PhPhotovoltaicDevice()
    pv.photovoltaic_renewable_energy = 1000

    hot_water = PhHotWaterSystem()
    hot_water.add_heater(PhHvacHotWaterHeaterElectric())
    hot_water.tank_1 = PhHvacHotWaterTank()
    trunk = PhHvacPipeTrunk()
    trunk.pipe_element = PhHvacPipeElement()
    trunk.pipe_element.add_segment(PhHvacPipeSegment(LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(3, 0, 0))))
    hot_water.add_distribution_piping(trunk)

    rooms = _rooms(100)
    segment = BldgSegment().as_read_only()
    for room in rooms:
        room.properties.ph.ph_bldg_segment = segment
        hvac = room.properties.ph_hvac
        hvac.set_ventilation_system(ventilation)
        hvac.add_heating_system(heating)
        hvac.add_heat_pump_system(heat_pump)
        hvac.add_supportive_device(supportive)
        hvac.add_exhaust_vent_device(dryer)
        hvac.add_renewable_device(pv)
        hvac.set_hot_water_system(hot_water)
    return Model("hvac", rooms)


def _timed(step: Callable[[], object]) -> tuple[object, float]:
    start = time.perf_counter()
    result = step()
    return result, round(time.perf_counter() - start, 4)


_MOVES = [0]
_original_move = PhThermalBridge.move


def _counted_move(self, moving_vec3D):
    _MOVES[0] += 1
    return _original_move(self, moving_vec3D)


PhThermalBridge.move = _counted_move  # type: ignore[method-assign]


def measure(build: Callable[[], Model], thermal_bridges: bool = False, chain: bool = False) -> dict:
    """Time each boundary and trace peak memory across the whole sequence."""
    gc.collect()
    tracemalloc.start()
    model, t_build = _timed(build)
    data, t_to_dict = _timed(model.to_dict)
    text, t_dumps = _timed(lambda: json.dumps(data))
    _, t_from_dict = _timed(lambda: Model.from_dict(json.loads(text)))
    copy, t_duplicate = _timed(model.duplicate)
    _MOVES[0] = 0
    _, t_move = _timed(lambda: copy.move(Vector3D(10, 0, 0)))
    moves = _MOVES[0]
    _, peak_to_move = tracemalloc.get_traced_memory()  # -- Same steps as the phase 00 baseline
    _, t_moved_to_dict = _timed(copy.to_dict)
    seconds = {
        "build": t_build,
        "to_dict": t_to_dict,
        "json_dumps": t_dumps,
        "from_dict": t_from_dict,
        "duplicate": t_duplicate,
        "move_10m": t_move,
        "moved_to_dict": t_moved_to_dict,
    }
    if thermal_bridges:
        v1_text = json.dumps(as_v1(json.loads(text)))
        _, seconds["v1_from_dict"] = _timed(lambda: Model.from_dict(json.loads(v1_text)))
        _MOVES[0] = 0
        copied, seconds["room_by_room_copy"] = _timed(lambda: copy_room_by_room(model))
        room_by_room_moves = _MOVES[0]
        _, seconds["room_by_room_to_dict"] = _timed(copied.to_dict)
    if chain:
        _, seconds["duplicate_chain_12"] = _timed(lambda: duplicate_chain(model))
        loaded = Model.from_dict(json.loads(text))  # -- Timed above as 'from_dict'
        loaded_copy, seconds["loaded_duplicate"] = _timed(loaded.duplicate)
        _, seconds["loaded_to_dict"] = _timed(loaded_copy.to_dict)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    raw = text.encode("utf-8")
    result = {
        "rooms": len(model.rooms),
        "seconds": seconds,
        "thermal_bridge_moves": moves,
        "hbjson_bytes": {"raw": len(raw), "gzip": len(gzip.compress(raw, 6))},
        "peak_traced_mb": round(peak / 1e6, 1),
        "peak_traced_mb_to_move": round(peak_to_move / 1e6, 1),
    }
    if thermal_bridges:
        result["room_by_room_thermal_bridge_moves"] = room_by_room_moves
    if chain:
        result["spaces"] = sum(len(room.properties.ph.spaces) for room in model.rooms)
        result["shades"] = len(model.shades)
    return result


def main() -> None:
    results = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "thermal_bridges": measure(thermal_bridge_model, thermal_bridges=True),
        "no_thermal_bridges": measure(lambda: thermal_bridge_model(0)),
        "hvac": measure(hvac_model),
        "spaces": measure(spaces_model, thermal_bridges=True, chain=True),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
