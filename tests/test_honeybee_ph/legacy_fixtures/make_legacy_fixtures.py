"""Generate the legacy HBJSON fixtures with a released honeybee-ph version.

Run with that version installed, its dependencies resolved as of its release date:

    uv venv --python 3.10 venv_<v>
    uv pip install --python venv_<v>/bin/python --exclude-newer <release-date> "honeybee-ph==<v>"
    venv_<v>/bin/python -I make_legacy_fixtures.py model_honeybee_ph_<v_underscored>.hbjson <v>

Not collected by pytest: the fixtures are committed output, this file documents how they were made.
"""

import json
import sys

from honeybee.model import Model
from honeybee.room import Room
from honeybee_energy.construction.opaque import OpaqueConstruction
from honeybee_energy.material.opaque import EnergyMaterial, EnergyMaterialNoMass
from ladybug_geometry.geometry3d import Face3D, Point3D

import honeybee_energy_ph
import honeybee_ph  # noqa
from honeybee_ph import space


def main(out_path, version):
    # type: (str, str) -> None
    room = Room.from_box("R1", 5, 5, 3)
    room.faces[1].apertures_by_ratio(0.3)
    nm = EnergyMaterialNoMass("NoMass Ins", 3.0)
    m = EnergyMaterial("Conc", 0.2, 1.7, 2300, 900)
    wall = OpaqueConstruction("Wall", [nm, m])
    for f in room.faces:
        if f.type.name == "Wall":
            f.properties.energy.construction = wall

    seg = space.SpaceFloorSegment()
    seg.geometry = Face3D([Point3D(0, 0, 0), Point3D(5, 0, 0), Point3D(5, 5, 0), Point3D(0, 5, 0)])
    flr = space.SpaceFloor()
    flr.add_floor_segment(seg)
    vol = space.SpaceVolume()
    vol.floor = flr
    sp = space.Space(room)
    sp.add_new_volumes([vol])
    room.properties.ph.add_new_space(sp)

    model = Model("Legacy_" + version.replace(".", "_"), [room])
    with open(out_path, "w") as f:
        json.dump(model.to_dict(), f, indent=1)
    print("wrote", out_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: make_legacy_fixtures.py <out.hbjson> <honeybee-ph version>")
    main(sys.argv[1], sys.argv[2])
