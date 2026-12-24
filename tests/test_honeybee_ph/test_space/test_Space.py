from copy import copy

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

import honeybee_ph._extend_honeybee_ph  # noqa: F401
from honeybee_ph import space


def test_Space_avg_clear_height_even_heights(floor_segment_geometry):
    sp = space.Space()

    # Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    sp.add_new_volumes([vol_1, vol_2])

    # ((100 * 2.5)+(100 * 2.5))/(100+100) -> (250+250)/200 -> 500/200 -> 2.5
    assert sp.avg_clear_height == 2.5
    assert sp.average_floor_weighting_factor == 1.0
    assert len(sp.floor_segment_surfaces) == 2


def test_Space_avg_clear_height_uneven_heights(floor_segment_geometry):
    sp = space.Space()

    # Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 1

    sp.add_new_volumes([vol_1, vol_2])

    # ((100 * 2)+(100 * 1))/(100+100) -> (200+100)/200 -> 300/200 -> 1.5
    assert sp.avg_clear_height == 1.5
    assert sp.average_floor_weighting_factor == 1.0
    assert len(sp.floor_segment_surfaces) == 2


# -- Transforms --


def test_Space_scale(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    # -- Scale the Space and all the Volumes, all the floors
    sp2 = sp.scale(3.28084)  # M --> FOOT

    assert sp2.floor_area == pytest.approx(2_152.7822)
    assert sp2.weighted_floor_area == pytest.approx(2_152.7822)
    assert sp2.avg_clear_height == pytest.approx(8.2021)
    assert sp2.net_volume == pytest.approx(17_657.34)
    assert sp2.average_floor_weighting_factor == 1.0
    assert len(sp2.floor_segment_surfaces) == 2


def test_Space_rotate(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    # -- Rotate the Space and all the Volumes, all the floors
    sp2 = sp.rotate(Vector3D(0, 0, 1), 90, Point3D(0, 0, 0))  # Rotate 90 degrees around Z axis

    assert sp2.floor_area == pytest.approx(200)
    assert sp2.weighted_floor_area == pytest.approx(200)
    assert sp2.avg_clear_height == pytest.approx(2.5)
    assert sp2.net_volume == pytest.approx(500)
    assert sp2.average_floor_weighting_factor == 1.0
    assert len(sp2.floor_segment_surfaces) == 2


def test_Space_move(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    # -- Move the Space and all the Volumes, all the floors
    sp2 = sp.move(Vector3D(1, 0, 0))

    assert sp2.floor_area == pytest.approx(200)
    assert sp2.weighted_floor_area == pytest.approx(200)
    assert sp2.avg_clear_height == pytest.approx(2.5)
    assert sp2.net_volume == pytest.approx(500)
    assert sp2.average_floor_weighting_factor == 1.0
    assert len(sp2.floor_segment_surfaces) == 2


def test_Space_reflect(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    # -- Reflect the Space and all the Volumes, all the floors
    sp2 = sp.reflect(Vector3D(1, 0, 0), Point3D(0, 0, 0))

    assert sp2.floor_area == pytest.approx(200)
    assert sp2.weighted_floor_area == pytest.approx(200)
    assert sp2.avg_clear_height == pytest.approx(2.5)
    assert sp2.net_volume == pytest.approx(500)
    assert sp2.average_floor_weighting_factor == 1.0
    assert len(sp2.floor_segment_surfaces) == 2


# -- Serialize --


def test_Space_serialize(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    d1 = sp.to_dict()
    o = space.Space.from_dict(d1, sp.host)
    d2 = o.to_dict()

    assert d1 == d2

    # -- Add User Data
    sp.user_data["test_key"] = "test_value"
    d3 = sp.to_dict()
    o2 = space.Space.from_dict(d3, sp.host)
    d4 = o2.to_dict()
    assert d3 == d4


# -- Duplicate --


def test_Space_duplicate(floor_segment_geometry):
    # --  Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1
    flr_seg_1.weighting_factor = 1.0

    flr_seg_2 = space.SpaceFloorSegment()
    flr_seg_2.geometry = floor_segment_geometry.flr_segment_2
    flr_seg_2.weighting_factor = 1.0

    # -- Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    floor_2 = space.SpaceFloor()
    floor_2.add_floor_segment(flr_seg_2)
    floor_2.geometry = floor_segment_geometry.flr_segment_2

    # -- Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    vol_2 = space.SpaceVolume()
    vol_2.floor = floor_2
    vol_2.avg_ceiling_height = 2.5

    # -- Build the Space
    sp = space.Space()
    sp.add_new_volumes([vol_1, vol_2])

    # -- duplicate
    new_sp = sp.duplicate(sp.host)

    # --
    assert new_sp.to_dict() == sp.to_dict()
    assert new_sp.floor_area == sp.floor_area
    assert new_sp.avg_clear_height == sp.avg_clear_height
    assert new_sp.weighted_floor_area == sp.weighted_floor_area
    assert new_sp.floor_area == sp.floor_area
    assert len(new_sp.volumes) == len(sp.volumes)
    assert len(new_sp.floor_segment_surfaces) == len(sp.floor_segment_surfaces)
    assert new_sp.quantity == sp.quantity
    assert new_sp.wufi_type == sp.wufi_type
    assert new_sp.name == sp.name
    assert new_sp.number == sp.number
    assert new_sp.host == sp.host


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume, space.Space])
def test_space_classes_from_dict_without_base_attrs(space_class):
    # -- 'identifier', 'display_name' and 'user_data' were added in v1.13.0; older HBJSON lacks them
    d = space_class().to_dict()
    for key in ("identifier", "display_name", "user_data"):
        d.pop(key, None)

    obj = space_class.from_dict(d, None) if space_class is space.Space else space_class.from_dict(d)
    assert obj.identifier
    assert obj.user_data == {}
    # -- Re-exported, the generated identifier is written and survives a round trip
    d2 = obj.to_dict()
    assert d2["identifier"] == obj.identifier
    obj2 = space_class.from_dict(d2, None) if space_class is space.Space else space_class.from_dict(d2)
    assert obj2.to_dict() == d2


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume, space.Space])
def test_space_classes_duplicate_does_not_alias_user_data(space_class):
    obj = space_class()
    if space_class is space.Space:
        obj.name = "Living"
        obj.number = "101"
    else:
        obj.display_name = "custom_display_name"
    obj.user_data["k"] = "original"

    dup = obj.duplicate()
    copied = copy(obj)

    assert dup.identifier == obj.identifier
    assert dup.display_name == obj.display_name
    assert dup.user_data == {"k": "original"}
    assert dup.user_data is not obj.user_data
    assert copied.user_data == {"k": "original"}
    assert copied.user_data is not obj.user_data
    assert dup.user_data is not copied.user_data

    dup.user_data["k"] = "mutated_dup"
    dup.user_data["extra"] = 1
    copied.user_data["k"] = "mutated_copy"

    assert obj.user_data == {"k": "original"}


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume, space.Space])
def test_space_classes_from_dict_does_not_alias_input_user_data(space_class):
    source_dict = space_class().to_dict()
    source_dict["user_data"] = {"k": 1}

    o1 = space_class.from_dict(source_dict, None) if space_class is space.Space else space_class.from_dict(source_dict)
    o2 = space_class.from_dict(source_dict, None) if space_class is space.Space else space_class.from_dict(source_dict)

    assert o1.user_data == {"k": 1}
    assert o1.user_data is not source_dict["user_data"]
    assert o2.user_data is not source_dict["user_data"]
    assert o1.user_data is not o2.user_data

    o1.user_data["k"] = 2
    o1.user_data["extra"] = "mutated"

    assert source_dict["user_data"] == {"k": 1}
    assert o2.user_data == {"k": 1}


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume, space.Space])
def test_space_classes_from_dict_missing_user_data_defaults_to_isolated_empty_dict(space_class):
    source_dict = space_class().to_dict()
    source_dict.pop("user_data", None)

    o1 = space_class.from_dict(source_dict, None) if space_class is space.Space else space_class.from_dict(source_dict)
    o2 = space_class.from_dict(source_dict, None) if space_class is space.Space else space_class.from_dict(source_dict)

    assert o1.user_data == {}
    assert o1.user_data is not o2.user_data

    o1.user_data["k"] = 1

    assert o2.user_data == {}


def test_model_duplicate_and_from_dict_isolate_space_hierarchy_user_data():
    hb_room = Room.from_box("room_0", 5, 5, 3)
    sp = space.Space.from_room(hb_room, 2.5)
    vol = sp.volumes[0]
    flr = vol.floor
    seg = flr.floor_segments[0]

    sp.user_data["space_key"] = "orig_space"
    vol.user_data["vol_key"] = "orig_vol"
    flr.user_data["flr_key"] = "orig_flr"
    seg.user_data["seg_key"] = "orig_seg"
    hb_room.properties.ph.add_new_space(sp)  # type: ignore

    model = Model("test_model", rooms=[hb_room])

    # -- Model.duplicate() isolation across all four Space hierarchy levels
    dup_model = model.duplicate()
    dup_sp = dup_model.rooms[0].properties.ph.spaces[0]  # type: ignore
    dup_vol = dup_sp.volumes[0]
    dup_flr = dup_vol.floor
    dup_seg = dup_flr.floor_segments[0]

    assert dup_sp.user_data is not sp.user_data
    assert dup_vol.user_data is not vol.user_data
    assert dup_flr.user_data is not flr.user_data
    assert dup_seg.user_data is not seg.user_data

    dup_sp.user_data["space_key"] = "mutated_space"
    dup_vol.user_data["vol_key"] = "mutated_vol"
    dup_flr.user_data["flr_key"] = "mutated_flr"
    dup_seg.user_data["seg_key"] = "mutated_seg"

    assert sp.user_data == {"space_key": "orig_space"}
    assert vol.user_data == {"vol_key": "orig_vol"}
    assert flr.user_data == {"flr_key": "orig_flr"}
    assert seg.user_data == {"seg_key": "orig_seg"}

    # -- Model.from_dict() isolation from input dict across all four levels
    model_dict = model.to_dict()
    loaded_1 = Model.from_dict(model_dict)
    loaded_2 = Model.from_dict(model_dict)

    l1_sp = loaded_1.rooms[0].properties.ph.spaces[0]  # type: ignore
    l1_vol = l1_sp.volumes[0]
    l1_flr = l1_vol.floor
    l1_seg = l1_flr.floor_segments[0]

    l1_sp.user_data["space_key"] = "loaded_mutated_space"
    l1_vol.user_data["vol_key"] = "loaded_mutated_vol"
    l1_flr.user_data["flr_key"] = "loaded_mutated_flr"
    l1_seg.user_data["seg_key"] = "loaded_mutated_seg"

    l2_sp = loaded_2.rooms[0].properties.ph.spaces[0]  # type: ignore
    l2_vol = l2_sp.volumes[0]
    l2_flr = l2_vol.floor
    l2_seg = l2_flr.floor_segments[0]

    assert l2_sp.user_data == {"space_key": "orig_space"}
    assert l2_vol.user_data == {"vol_key": "orig_vol"}
    assert l2_flr.user_data == {"flr_key": "orig_flr"}
    assert l2_seg.user_data == {"seg_key": "orig_seg"}

    space_dict = model_dict["rooms"][0]["properties"]["ph"]["spaces"][0]
    vol_dict = space_dict["volumes"][0]
    flr_dict = vol_dict["floor"]
    seg_dict = flr_dict["floor_segments"][0]
    assert space_dict["user_data"] == {"space_key": "orig_space"}
    assert vol_dict["user_data"] == {"vol_key": "orig_vol"}
    assert flr_dict["user_data"] == {"flr_key": "orig_flr"}
    assert seg_dict["user_data"] == {"seg_key": "orig_seg"}


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume, space.Space])
@pytest.mark.parametrize(
    "base_patch",
    [
        {},
        {"identifier": None, "display_name": None, "user_data": None},
    ],
)
def test_space_classes_from_dict_missing_or_none_base_attrs_preserve_defaults(space_class, base_patch):
    source_dict = space_class().to_dict()
    source_dict.pop("identifier", None)
    source_dict.pop("display_name", None)
    source_dict.pop("user_data", None)
    source_dict.update(base_patch)

    restored = (
        space_class.from_dict(source_dict, None) if space_class is space.Space else space_class.from_dict(source_dict)
    )

    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.user_data == {}
    if space_class is not space.Space:
        assert restored.display_name == restored.identifier


@pytest.mark.parametrize("space_class", [space.SpaceFloorSegment, space.SpaceFloor, space.SpaceVolume])
def test_space_subclasses_from_dict_track_identifier_and_keep_empty_display_name(space_class):
    source_dict = space_class().to_dict()
    source_dict["identifier"] = "explicit-space-id"
    source_dict["display_name"] = None

    restored = space_class.from_dict(source_dict)
    assert restored.identifier == "explicit-space-id"
    assert restored.display_name == "explicit-space-id"

    source_dict["display_name"] = ""
    restored_empty = space_class.from_dict(source_dict)
    assert restored_empty.display_name == ""


def test_Space_duplicate_shares_faces_and_keeps_edits_local():
    """Copies share the immutable Face3D objects; changing a copy never reaches the original."""
    hb_room = Room.from_box("SharedFaces")
    original = space.Space.from_room(hb_room, avg_ceiling_height=2.5)
    before = original.to_dict()

    dup = original.duplicate()
    vol, dup_vol = original.volumes[0], dup.volumes[0]
    seg, dup_seg = original.floor_segments[0], dup.floor_segments[0]
    assert dup_vol.geometry is not vol.geometry
    assert all(a is b for a, b in zip(dup_vol.geometry, vol.geometry))
    assert dup_vol.floor.geometry is vol.floor.geometry
    assert dup_seg.geometry is seg.geometry

    dup_vol.geometry.append(dup_vol.geometry[0].move(Vector3D(0, 0, 9)))
    dup_vol.floor.geometry = dup_vol.floor.geometry.move(Vector3D(1, 0, 0))
    dup_seg.geometry = dup_seg.geometry.move(Vector3D(1, 0, 0))
    dup_seg.weighting_factor = 0.5
    dup.duplicate().volumes[0].clear_volume_geometry()
    dup_vol.clear_volume_geometry()

    assert original.to_dict() == before
