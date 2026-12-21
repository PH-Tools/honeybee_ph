# -*- coding: utf-8 -*-
"""Measure shared-resource cost for the shared collections v2 refactor.

Two synthetic Models, built from scratch on every run:

* ``thermal_bridges``: 315 HB Rooms in one Building Segment sharing 113 runs.
* ``hvac``: 100 HB Rooms sharing one each of the seven PH-HVAC categories.

For each, the script times build, serialization, JSON reload, duplicate and
a 10 m move, and reports raw and gzip HBJSON size and peak traced memory.
Run it with the repository interpreter from the repository root:

    .venv/bin/python scripts/shared_collections_benchmark.py

Results print as JSON. Record them in the shared collections v2 tracker, not
here. Timings vary by machine; compare runs on the same machine only.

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
from ladybug_geometry.geometry3d.line import LineSegment3D
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment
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


def thermal_bridge_model() -> Model:
    """315 HB Rooms, one Building Segment, 113 shared 3 m runs (v1 segment dictionary)."""
    segment = BldgSegment()
    for i in range(113):
        run = PhThermalBridge("TB{}".format(i), LineSegment3D.from_end_points(Point3D(0, i, 0), Point3D(3, i, 0)))
        run.psi_value = 0.10
        segment.add_new_thermal_bridge(run)
    rooms = _rooms(315)
    for room in rooms:
        room.properties.ph.ph_bldg_segment = segment
    return Model("thermal_bridges", rooms)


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
    segment = BldgSegment()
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


def measure(build: Callable[[], Model]) -> dict:
    """Time each boundary and trace peak memory across the whole sequence."""
    gc.collect()
    tracemalloc.start()
    model, t_build = _timed(build)
    data, t_to_dict = _timed(model.to_dict)
    text, t_dumps = _timed(lambda: json.dumps(data))
    _, t_from_dict = _timed(lambda: Model.from_dict(json.loads(text)))
    copy, t_duplicate = _timed(model.duplicate)
    _, t_move = _timed(lambda: copy.move(Vector3D(10, 0, 0)))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    raw = text.encode("utf-8")
    return {
        "rooms": len(model.rooms),
        "seconds": {
            "build": t_build,
            "to_dict": t_to_dict,
            "json_dumps": t_dumps,
            "from_dict": t_from_dict,
            "duplicate": t_duplicate,
            "move_10m": t_move,
        },
        "hbjson_bytes": {"raw": len(raw), "gzip": len(gzip.compress(raw, 6))},
        "peak_traced_mb": round(peak / 1e6, 1),
    }


def main() -> None:
    results = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "thermal_bridges": measure(thermal_bridge_model),
        "hvac": measure(hvac_model),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
