"""Generate the legacy hot-water HBJSON fixtures with a released honeybee-ph version.

Pipe segments before v1.28.0 stored a nominal-diameter enum ('diameter_value'), a thickness
in meters ('insulation_thickness_m' in v1.25.x, 'insulation_thickness' after) and 'water_temp'.
Before v1.28.10 the heat-pump water heater was 'PhHvacHotWaterHeaterHeatPump'.
The fixtures were written by 1.25.0, 1.27.4 and 1.28.9. Run with that version installed:

    uv venv --python 3.10 venv_<v>
    uv pip install --python venv_<v>/bin/python --exclude-newer <release-date> "honeybee-ph==<v>"
    venv_<v>/bin/python -I make_legacy_fixtures.py model_hot_water_honeybee_ph_<v_underscored>.hbjson <v>

Not collected by pytest: the fixtures are committed output, this file documents how they were made.
"""

import json
import sys

from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import LineSegment3D, Point3D

import honeybee_energy_ph
import honeybee_ph  # noqa
import honeybee_phhvac
from honeybee_phhvac import hot_water_devices as hwd
from honeybee_phhvac import hot_water_piping as hwp
from honeybee_phhvac.hot_water_system import PhHotWaterSystem


def seg(x, diameter, thickness, water_temp, material):
    s = hwp.PhHvacPipeSegment(LineSegment3D.from_end_points(Point3D(x, 0, 0), Point3D(x + 2, 0, 0)))
    if hasattr(s, "diameter_mm"):
        s.diameter_mm, s.insulation_thickness_mm, s.water_temp_c = diameter[1], thickness[1], water_temp
    else:
        s.diameter = hwp.PhPipeDiameter(diameter[0])
        setattr(
            s,
            "insulation_thickness_m" if hasattr(s, "insulation_thickness_m") else "insulation_thickness",
            thickness[0],
        )
        s.water_temp = water_temp
    s.material = hwp.PhHvacPipeMaterial(material)
    s.insulation_conductivity = 0.035
    s.daily_period = 18
    return s


def element(*segments):
    e = hwp.PhHvacPipeElement()
    for s in segments:
        e.add_segment(s)
    return e


def main(out_path, version):
    # type: (str, str) -> None
    room = Room.from_box("R1", 5, 5, 3)
    hw = PhHotWaterSystem()
    hw.display_name = "Legacy_HW"
    heater = hwd.PhHvacHotWaterHeaterHeatPump()
    heater.display_name = "HPWH"
    heater.percent_coverage = 0.8
    heater.annual_COP = 3.1
    heater.annual_system_perf_ratio = 0.42
    heater.annual_energy_factor = 3.6
    hw.add_heater(heater)

    # -- (enum index, mm) pairs and (legacy thickness, mm) pairs
    trunk = hwp.PhHvacPipeTrunk()
    trunk.pipe_element = element(seg(0, (8, 50.8), (0.019, 19.0), 55.0, 6))
    branch = hwp.PhHvacPipeBranch()
    branch.pipe_element = element(seg(2, (3, 15.875), (0.0, 0.0), 55.0, 6))
    branch.add_fixture(element(seg(4, (1, 9.525), (0.0, 0.0), 55.0, 6)))
    trunk.add_branch(branch)
    hw.add_distribution_piping(trunk)
    hw.add_recirc_piping(element(seg(6, (5, 25.4), ("1in", 25.4), 52.0, 1)))

    room.properties.ph_hvac.set_hot_water_system(hw)
    model = Model("Legacy_HVAC_" + version.replace(".", "_"), [room])
    with open(out_path, "w") as f:
        json.dump(model.to_dict(), f, indent=1)
    print("wrote", out_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: make_legacy_fixtures.py <out.hbjson> <honeybee-ph version>")
    main(sys.argv[1], sys.argv[2])
