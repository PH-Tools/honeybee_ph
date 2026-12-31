# -*- coding: utf-8 -*-
# -*- Python Version: 3.10 -*-

"""Tests for Shade and Face properties in standalone and Model HBJSON."""

import json

import pytest
from honeybee.face import Face
from honeybee.model import Model
from honeybee.room import Room
from honeybee.shade import Shade
from ladybug_geometry.geometry3d import Face3D, Point3D

import honeybee_ph  # noqa: F401  -- registers the .ph properties
import honeybee_phhvac  # noqa: F401  -- registers the .ph_hvac properties


def _build_model():
    room = Room.from_box("Test_Room", 5, 5, 3)
    shade_geometry = Face3D([Point3D(0, 0, 4), Point3D(5, 0, 4), Point3D(5, 5, 4), Point3D(0, 5, 4)])
    shade = Shade("Test_Shade", shade_geometry)
    model = Model("Test_Model", [room], orphaned_shades=[shade])
    return model, room, shade


def test_blank_shade_and_face_properties_are_omitted():
    model, _room, _shade = _build_model()

    d1 = model.to_dict()

    shade_properties = d1["orphaned_shades"][0]["properties"]
    assert "ph" not in shade_properties
    assert "ph_hvac" not in shade_properties
    for face in d1["rooms"][0]["faces"]:
        assert "ph" not in face["properties"]
        assert "ph_hvac" not in face["properties"]

    model2 = Model.from_dict(d1)
    assert model2.to_dict() == d1


def test_non_zero_id_num_is_written_and_round_trips():
    model, room, shade = _build_model()
    shade.properties.ph.id_num = 7
    room.faces[0].properties.ph.id_num = 3

    d1 = model.to_dict()

    shade_properties = d1["orphaned_shades"][0]["properties"]
    assert shade_properties["ph"]["id_num"] == 7
    assert "ph_hvac" not in shade_properties
    face_properties = d1["rooms"][0]["faces"][0]["properties"]
    assert face_properties["ph"]["id_num"] == 3
    assert "ph_hvac" not in face_properties

    model2 = Model.from_dict(d1)
    assert model2.orphaned_shades[0].properties.ph.id_num == 7
    assert model2.rooms[0].faces[0].properties.ph.id_num == 3


def test_id_num_returns_to_the_right_shade_and_face_when_others_are_blank():
    def _geometry(z):
        return Face3D([Point3D(0, 0, z), Point3D(5, 0, z), Point3D(5, 5, z), Point3D(0, 5, z)])

    room = Room.from_box("Test_Room", 5, 5, 3)
    room.add_outdoor_shade(Shade("Room_Blank", _geometry(4)))
    room.faces[0].add_outdoor_shade(Shade("Face_Shade", _geometry(5)))
    orphaned_face = Face("Orphaned_Face", _geometry(6))
    orphaned_face.add_outdoor_shade(Shade("Orphaned_Face_Blank", _geometry(7)))
    orphaned_shades = [Shade("Blank", _geometry(8)), Shade("Numbered", _geometry(9))]
    model = Model("Test_Model", [room], orphaned_faces=[orphaned_face], orphaned_shades=orphaned_shades)
    room.faces[0].shades[0].properties.ph.id_num = 7
    orphaned_shades[1].properties.ph.id_num = 8
    room.faces[2].properties.ph.id_num = 3
    orphaned_face.properties.ph.id_num = 4

    d1 = model.to_dict()
    model2 = Model.from_dict(d1)

    def _id_nums(hb_objects):
        return {obj.identifier: obj.properties.ph.id_num for obj in hb_objects}

    assert _id_nums(model2.shades) == _id_nums(model.shades)
    assert _id_nums(model2.faces) == _id_nums(model.faces)
    assert model2.to_dict() == d1


def test_standalone_shade_and_face_still_write_blank_properties():
    model, room, shade = _build_model()

    for hb_object in (shade, room.faces[0]):
        properties = hb_object.to_dict()["properties"]
        assert properties["ph"]["id_num"] == 0
        assert "type" in properties["ph_hvac"]


def test_old_dict_with_blank_properties_still_loads():
    model, _room, _shade = _build_model()
    d1 = model.to_dict()

    shade_properties = d1["orphaned_shades"][0]["properties"]
    shade_properties["ph"] = {"type": "ShadePhPropertiesAbridged", "id_num": 0}
    shade_properties["ph_hvac"] = {"type": "ShadePhHvacPropertiesAbridged"}
    face_properties = d1["rooms"][0]["faces"][0]["properties"]
    face_properties["ph"] = {"type": "FacePhPropertiesAbridged", "id_num": 0}
    face_properties["ph_hvac"] = {"type": "FacePhHvacPropertiesAbridged"}

    model2 = Model.from_dict(d1)
    assert model2.orphaned_shades[0].properties.ph.id_num == 0
    assert model2.rooms[0].faces[0].properties.ph.id_num == 0


def test_applying_blank_properties_resets_an_existing_id_num():
    model, room, shade = _build_model()
    blank = model.to_dict()
    shade.properties.ph.id_num = 7
    room.faces[0].properties.ph.id_num = 3

    model.properties.ph.apply_properties_from_dict(blank)

    assert model.shades[0].properties.ph.id_num == 0
    assert model.faces[0].properties.ph.id_num == 0


def test_opaque_shading_stays_with_each_face_sharing_a_construction():
    model, room, _shade = _build_model()
    walls = room.walls
    construction = walls[0].properties.energy.construction
    assert all(wall.properties.energy.construction is construction for wall in walls)
    expected = {}
    for wall, (id_num, factor) in zip(walls, [(0, None), (0, 0.0), (3, 0.4), (4, 1.0)]):
        ph = wall.properties.ph
        assert ph.opaque_shading_factor is None
        ph.id_num = id_num
        if factor is not None:
            ph.opaque_shading_factor = factor
        expected[wall.identifier] = (id_num, factor)

    def _values(faces):
        return {f.identifier: (f.properties.ph.id_num, f.properties.ph.opaque_shading_factor) for f in faces}

    standalone = json.loads(json.dumps([wall.to_dict() for wall in walls]))
    assert _values(Face.from_dict(data) for data in standalone) == expected
    saved = json.loads(json.dumps(model.to_dict()))
    assert _values(Model.from_dict(saved).rooms[0].walls) == expected

    abridged = {f["identifier"]: f["properties"] for f in saved["rooms"][0]["faces"]}
    for record in standalone:
        identifier = record["identifier"]
        id_num, factor = expected[identifier]
        fields = {"id_num": id_num}
        if factor is None:
            assert "ph" not in abridged[identifier]
        else:
            fields["opaque_shading_factor"] = factor
            assert abridged[identifier]["ph"] == {"type": "FacePhPropertiesAbridged", **fields}
        assert record["properties"]["ph"] == {"type": "FacePhProperties", **fields}


def test_opaque_shading_copy_and_clear():
    face = Room.from_box("Test").walls[0]
    ph = face.properties.ph
    ph.id_num = 7
    ph.opaque_shading_factor = 0
    copied = face.duplicate()
    assert copied.properties.ph.host is copied
    assert copied.properties.ph.id_num == 7
    assert copied.properties.ph.opaque_shading_factor == 0.0
    ph.opaque_shading_factor = None
    assert copied.properties.ph.opaque_shading_factor == 0.0
    assert ph.to_dict(abridged=True)["ph"] == {"type": "FacePhPropertiesAbridged", "id_num": 7}
    assert ph.to_dict()["ph"] == {"type": "FacePhProperties", "id_num": 7}


@pytest.mark.parametrize("legacy", [None, {"type": "FacePhPropertiesAbridged", "id_num": 9}])
def test_legacy_face_properties_clear_opaque_shading(legacy):
    model, room, _shade = _build_model()
    data = model.to_dict()
    if legacy is not None:
        data["rooms"][0]["faces"][0]["properties"]["ph"] = legacy
    ph = room.faces[0].properties.ph
    ph.opaque_shading_factor = 0.4
    model.properties.ph.apply_properties_from_dict(data)
    assert ph.opaque_shading_factor is None
    assert ph.id_num == (9 if legacy else 0)


@pytest.mark.parametrize("value", [True, False, "0.4", float("nan"), float("inf"), -float("inf"), -0.01, 1.01, 10**400])
def test_invalid_opaque_shading_is_rejected(value):
    face = Room.from_box("Test").walls[0]
    ph = face.properties.ph
    ph.opaque_shading_factor = 0.4
    with pytest.raises(ValueError, match="opaque_shading_factor"):
        ph.opaque_shading_factor = value
    assert ph.opaque_shading_factor == 0.4
    with pytest.raises(ValueError, match="opaque_shading_factor"):
        ph.from_dict({"type": "FacePhProperties", "opaque_shading_factor": value}, face)
    with pytest.raises(ValueError, match="opaque_shading_factor"):
        ph.apply_properties_from_dict({"type": "FacePhPropertiesAbridged", "opaque_shading_factor": value})
