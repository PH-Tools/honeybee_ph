# -*- coding: utf-8 -*-
# -*- Python Version: 3.10 -*-

"""Tests for blank Shade/Face ph and ph_hvac properties (#247)."""

from honeybee.model import Model
from honeybee.room import Room
from honeybee.shade import Shade

import honeybee_ph  # noqa: F401  -- registers the .ph properties
import honeybee_phhvac  # noqa: F401  -- registers the .ph_hvac properties
from ladybug_geometry.geometry3d import Face3D, Point3D


def _build_model():
    room = Room.from_box("Test_Room", 5, 5, 3)
    shade_geometry = Face3D(
        [Point3D(0, 0, 4), Point3D(5, 0, 4), Point3D(5, 5, 4), Point3D(0, 5, 4)]
    )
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
