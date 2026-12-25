"""A loaded SpaceVolume builds its faces the first time its geometry is read, not on load."""

import json
import pickle
from copy import deepcopy

import pytest
from ladybug_geometry.geometry3d.face import Face3D
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
from ladybug_geometry.geometry3d.polyface import Polyface3D

from honeybee_ph import space

ORIGIN = Point3D(0, 0, 0)


def _faces(hole=False):
    """The faces of a tilted, rotated box, so that its planes are not round numbers."""
    boundary = [Point3D(1, 2, 0), Point3D(5.3, 2.2, 0), Point3D(5, 6.1, 0), Point3D(1, 6, 0)]
    holes = [[Point3D(2, 3, 0), Point3D(2, 4, 0), Point3D(3, 4, 0)]] if hole else None
    face = Face3D(boundary, holes=holes).rotate_xy(0.7, ORIGIN).rotate(Vector3D(1, 0, 0), 0.3, ORIGIN)
    return list(Polyface3D.from_offset_face(face, 2.5).faces)


def _volume_dict(face_dicts=None):
    """A volume as read from a file. Its floor has no geometry, so every face built belongs to the volume."""
    volume = space.SpaceVolume()
    volume.display_name = "Living"
    volume_dict = volume.to_dict()
    volume_dict["geometry"] = [f.to_dict() for f in _faces(hole=True)] if face_dicts is None else face_dicts
    return json.loads(json.dumps(volume_dict))


def _as_loaded_before(face_dicts):
    """What to_dict() wrote when every face was built on load."""
    return [Face3D.from_dict(d).to_dict() for d in face_dicts]


@pytest.fixture
def faces_built(monkeypatch):
    """A list that grows by one each time a Face3D is built."""
    built = []
    original_init = Face3D.__init__

    def _counted_init(self, *args, **kwargs):
        built.append(self)
        original_init(self, *args, **kwargs)

    monkeypatch.setattr(Face3D, "__init__", _counted_init)
    return built


def test_load_duplicate_and_to_dict_build_no_volume_faces(faces_built):
    source = space.Space()
    source.add_new_volumes(space.SpaceVolume())
    space_dict = source.to_dict()
    space_dict["volumes"] = [_volume_dict()]
    del faces_built[:]

    loaded = space.Space.from_dict(space_dict, None)
    written = loaded.duplicate().duplicate().to_dict()
    assert faces_built == []

    assert written["volumes"][0]["geometry"] == _as_loaded_before(space_dict["volumes"][0]["geometry"])


def test_faces_are_built_once_for_all_copies(faces_built):
    volume = space.SpaceVolume.from_dict(_volume_dict())
    copies = [volume.duplicate(), volume.duplicate().duplicate(), volume]
    del faces_built[:]

    first = copies[0].geometry
    assert len(faces_built) == len(first)
    for other in copies[1:]:
        assert other.geometry is not first
        assert all(a is b for a, b in zip(other.geometry, first))
    assert len(faces_built) == len(first)


def test_loaded_geometry_reads_edits_and_transforms_as_a_list():
    volume_dict = _volume_dict()
    built = [Face3D.from_dict(d) for d in volume_dict["geometry"]]
    volume = space.SpaceVolume.from_dict(volume_dict)
    moved = volume.move(Vector3D(1, 2, 3))
    unread_copy = volume.duplicate()

    assert [f.to_dict() for f in volume.geometry] == [f.to_dict() for f in built]
    assert volume.geometry is volume.geometry
    assert [f.to_dict() for f in moved.geometry] == [f.move(Vector3D(1, 2, 3)).to_dict() for f in built]

    volume.geometry.append(built[0])
    assert len(volume.to_dict()["geometry"]) == len(built) + 1
    assert len(unread_copy.geometry) == len(built)

    new_faces = [built[0]]
    unread_copy = moved.duplicate()
    unread_copy.geometry = new_faces
    assert unread_copy.geometry is new_faces
    unread_copy.clear_volume_geometry()
    assert unread_copy.to_dict()["geometry"] == []


def test_assigning_or_clearing_replaces_unread_geometry():
    volume = space.SpaceVolume.from_dict(_volume_dict())
    assigned, cleared = volume.duplicate(), volume.duplicate()

    assigned.geometry = _faces()[:1]
    cleared.clear_volume_geometry()

    assert len(assigned.to_dict()["geometry"]) == 1
    assert cleared.geometry == cleared.to_dict()["geometry"] == []
    assert len(volume.to_dict()["geometry"]) == len(_volume_dict()["geometry"])


@pytest.mark.parametrize("canonical", [True, False])
def test_unread_geometry_is_isolated_from_input_output_and_copies(canonical):
    volume_dict = _volume_dict()
    if not canonical:
        for face_dict in volume_dict["geometry"]:
            del face_dict["plane"]
    expected = _as_loaded_before(volume_dict["geometry"])
    volume = space.SpaceVolume.from_dict(volume_dict)
    copied = volume.duplicate()

    # -- Edit the input after the load
    for face_dict in volume_dict["geometry"]:
        face_dict["boundary"][0][0] = 999.0
        face_dict["boundary"].pop()
        for hole in face_dict.get("holes", []):
            hole[0][0] = 999.0
        face_dict.get("plane", {})["n"] = [0, 0, 0]

    # -- Edit what a copy wrote
    written = copied.to_dict()
    for face_dict in written["geometry"]:
        face_dict["boundary"].pop()
        face_dict["plane"]["n"] = None
        face_dict["mesh"] = "edited"
        for hole in face_dict.get("holes", []):
            hole.pop()

    assert volume.to_dict()["geometry"] == expected
    assert copied.to_dict()["geometry"] == expected


def _without_plane(d):
    del d["plane"]


def _null_plane(d):
    d["plane"] = None


def _without_plane_x(d):
    del d["plane"]["x"]


def _long_normal(d):
    d["plane"]["n"] = [v * 3 for v in d["plane"]["n"]]


def _clockwise(d):
    d["boundary"].reverse()


def _with_mesh(d):
    d["mesh"] = Face3D.from_dict(d).triangulated_mesh3d.to_dict()


def _null_holes(d):
    d["holes"] = d.get("holes")


def _empty_holes(d):
    d["holes"] = d.get("holes", [])


def _fourth_coordinate(d):
    d["boundary"] = [pt + [0] for pt in d["boundary"]]
    d["plane"]["o"].append(0)


def _unknown_key(d):
    d["user_data"] = {"a": 1}


def _zero_area(d):
    d["boundary"] = [d["boundary"][0], d["boundary"][1], d["boundary"][0]]
    d.pop("holes", None)


def _hole_on_a_boundary_of_many_vertices():
    """Above 400 vertices, Ladybug merges holes another way, which fails if a hole lies on the boundary."""
    side = [i / 51.0 for i in range(51)]
    loop = [[v, 0, 0] for v in side] + [[1, v, 0] for v in side]
    loop += [[1 - v, 1, 0] for v in side] + [[0, 1 - v, 0] for v in side]
    plane = {"type": "Plane", "n": [0, 0, 1], "o": [0, 0, 0], "x": [1, 0, 0]}
    return {"boundary": loop, "holes": [loop[::-1]], "plane": plane}


@pytest.mark.parametrize("include_mesh", [False, True])
@pytest.mark.parametrize(
    "edit",
    [
        lambda d: None,
        _without_plane,
        _null_plane,
        _without_plane_x,
        _long_normal,
        _clockwise,
        _with_mesh,
        _null_holes,
        _empty_holes,
        _fourth_coordinate,
        _unknown_key,
    ],
)
def test_saving_writes_the_same_as_when_faces_were_built_on_load(edit, include_mesh):
    volume_dict = _volume_dict()
    for face_dict in volume_dict["geometry"]:
        edit(face_dict)
    expected = []
    for face_dict in volume_dict["geometry"]:
        face = Face3D.from_dict(face_dict)
        expected.append(face.to_dict())
        if include_mesh:
            expected[-1]["mesh"] = face.triangulated_mesh3d.to_dict()

    written = space.SpaceVolume.from_dict(volume_dict).duplicate().to_dict(include_mesh=include_mesh)

    assert written["geometry"] == expected
    assert json.dumps(written["geometry"], sort_keys=True) == json.dumps(expected, sort_keys=True)


def test_saving_builds_only_the_faces_that_ladybug_would_change(faces_built):
    volume_dict = _volume_dict()
    _without_plane(volume_dict["geometry"][0])
    _clockwise(volume_dict["geometry"][3])
    expected = _as_loaded_before(volume_dict["geometry"])
    del faces_built[:]

    volume = space.SpaceVolume.from_dict(volume_dict)
    assert volume.duplicate().to_dict()["geometry"] == expected
    assert volume.to_dict()["geometry"] == expected
    assert len(faces_built) == 2

    assert [f.to_dict() for f in volume.geometry] == expected
    assert len(faces_built) == len(expected)


def test_saving_keeps_the_boundary_order_ladybug_gives_far_from_the_plane_origin():
    # -- So far away, rounding makes Ladybug see this small square as clockwise
    a, b = 5000000.0, 5000000.032
    plane = {"type": "Plane", "n": [0, 0, 1], "o": [0, 0, 0], "x": [1, 0, 0]}
    square = {"type": "Face3D", "boundary": [[a, a, 0], [b, a, 0], [b, b, 0], [a, b, 0]], "plane": plane}

    written = space.SpaceVolume.from_dict(_volume_dict([square])).to_dict()["geometry"]

    assert written == _as_loaded_before([square])


def test_saving_whole_numbers_and_zero_area_faces_is_unchanged():
    plane = {"type": "Plane", "n": [0, 0, 1], "o": [0, 0, 0], "x": [1, 0, 0]}
    whole = {"type": "Face3D", "boundary": [[0, 0, 0], [4, 0, 0], [4, 4, 0]], "plane": plane}
    flat = json.loads(json.dumps(whole))
    _zero_area(flat)

    written = space.SpaceVolume.from_dict(_volume_dict([whole, flat])).to_dict()["geometry"]

    assert json.dumps(written, sort_keys=True) == json.dumps(_as_loaded_before([whole, flat]), sort_keys=True)


@pytest.mark.parametrize(
    "bad_values",
    [
        {"boundary": [[0, 0, 0], [1, 0, 0]]},
        {"boundary": [[0, 0, 0], [1, 0, 0], ["a", 1, 0]]},
        {"boundary": None},
        {"plane": {"n": [0, 0, 1], "o": [0, 0, 0], "x": [0, 0, 1]}},
        {"holes": [[[0, 0, 0], [1, 0, 0]]]},
        {"holes": False},
        {"boundary": [{"0": 0, "1": 0, "2": 0}, [1, 0, 0], [1, 1, 0]]},
        {"boundary": [[0, 0], [1, 0, 0], [1, 1, 0]]},
        _hole_on_a_boundary_of_many_vertices(),
    ],
)
def test_invalid_geometry_loads_and_names_its_volume_when_read_or_saved(bad_values):
    volume_dict = _volume_dict()
    volume_dict["geometry"][1].update(bad_values)

    volume = space.SpaceVolume.from_dict(volume_dict).duplicate()

    for use in (lambda: volume.geometry, volume.to_dict, lambda: volume.move(Vector3D(1, 0, 0))):
        with pytest.raises(ValueError) as error:
            use()
        assert "Living" in str(error.value)
        assert volume.identifier in str(error.value)
        assert "face 2 of" in str(error.value)

    volume.geometry = _faces()  # -- Replacing the geometry repairs the volume
    assert len(volume.to_dict()["geometry"]) == len(_faces())


def test_unread_volume_survives_deepcopy_and_pickle():
    volume_dict = _volume_dict()
    volume = space.SpaceVolume.from_dict(volume_dict)
    expected = _as_loaded_before(volume_dict["geometry"])

    for clone in (deepcopy(volume), pickle.loads(pickle.dumps(volume))):
        assert clone.to_dict()["geometry"] == expected
        assert [f.to_dict() for f in clone.geometry] == expected


def test_volume_pickled_before_geometry_was_a_property_still_loads():
    volume = space.SpaceVolume()
    faces = _faces()
    older_state = dict(vars(volume))
    older_state.pop("_geometry")
    older_state.pop("_unread_faces", None)
    older_state["geometry"] = faces

    restored = space.SpaceVolume.__new__(space.SpaceVolume)
    restored.__setstate__(older_state)

    assert restored.geometry is faces
    assert "geometry" not in vars(restored)
