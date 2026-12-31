# -*- coding: utf-8 -*-
# -*- Python Version: 3.10 -*-

"""Tests for safe alignment and preflight validation in ModelPhProperties.apply_properties_from_dict."""

import copy

import pytest
from honeybee.aperture import Aperture
from honeybee.door import Door
from honeybee.face import Face
from honeybee.model import Model
from honeybee.room import Room
from honeybee.shade import Shade
from honeybee.shademesh import ShadeMesh
from honeybee_energy.load.equipment import ElectricEquipment
from ladybug_geometry.geometry3d import Face3D, LineSegment3D, Mesh3D, Point3D

import honeybee_ph  # noqa: F401  -- registers .properties.ph
import honeybee_phhvac  # noqa: F401  -- registers .properties.ph_hvac
from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_energy_ph.construction.window import PhApertureInstallType
from honeybee_energy_ph.load.ph_equipment import PhDishwasher
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_ph.foundations import PhSlabOnGrade
from honeybee_ph.properties.aperture import ShadingDimensions
from honeybee_ph.properties.room import PhSpecificHeatCapacity
from honeybee_ph.space import Space, SpaceFloor, SpaceFloorSegment, SpaceVolume
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
from honeybee_ph_utils import enumerables


def _rect(z=0.0, x=0.0):
    return Face3D(
        [
            Point3D(x, 0, z),
            Point3D(x + 2, 0, z),
            Point3D(x + 2, 2, z),
            Point3D(x, 2, z),
        ]
    )


def _vertical_rect(x=1.0, y=0.0, z=0.5):
    return Face3D(
        [
            Point3D(x, y, z),
            Point3D(x + 1, y, z),
            Point3D(x + 1, y, z + 1),
            Point3D(x, y, z + 1),
        ]
    )


def _make_space(name="Living", host=None):
    sp = Space(host)
    sp.name = name
    seg = SpaceFloorSegment()
    seg.geometry = _rect(0.0)
    floor = SpaceFloor()
    floor.add_floor_segment(seg)
    vol = SpaceVolume()
    vol.floor = floor
    vol.avg_ceiling_height = 2.7
    sp.add_new_volumes([vol])
    return sp


def _install_type(name, psi):
    install_type = PhApertureInstallType(name)
    install_type.display_name = name
    install_type.psi_install = psi
    return install_type


def _box_model():
    room = Room.from_box("Box_Room", 5, 5, 3)
    return Model("Box_Model", [room]), room


# -----------------------------------------------------------------------------
# -- Issue #299 Reproductions


def test_repro_1_swapped_walls_rejected_before_changing_host():
    """Issue #299 case 1: swapped wall dicts must not transfer PH values to the wrong Face."""
    model, room = _box_model()
    front = room.faces[1]
    right = room.faces[2]
    front.properties.ph.id_num = 7
    front.properties.ph.opaque_shading_factor = 0.0

    data = model.to_dict()
    faces_data = data["rooms"][0]["faces"]
    faces_data[1], faces_data[2] = faces_data[2], faces_data[1]

    with pytest.raises(ValueError, match=front.identifier) as exc_info:
        model.properties.ph.apply_properties_from_dict(data)

    msg = str(exc_info.value)
    assert right.identifier in msg
    assert "Model.from_dict" in msg

    # -- Host Model is completely unchanged
    assert front.properties.ph.id_num == 7
    assert front.properties.ph.opaque_shading_factor == 0.0
    assert right.properties.ph.id_num == 0
    assert right.properties.ph.opaque_shading_factor is None

    # -- Fresh Model.from_dict(data) keeps the values on the front wall
    fresh = Model.from_dict(data)
    fresh_by_id = {f.identifier: f for f in fresh.faces}
    assert fresh_by_id[front.identifier].properties.ph.id_num == 7
    assert fresh_by_id[front.identifier].properties.ph.opaque_shading_factor == 0.0
    assert fresh_by_id[right.identifier].properties.ph.id_num == 0
    assert fresh_by_id[right.identifier].properties.ph.opaque_shading_factor is None


def test_repro_2_invalid_face_property_leaves_no_partial_changes():
    """Issue #299 case 2: an invalid factor on a later wall must not leave earlier edits on the live Model."""
    model, room = _box_model()
    wall_0 = room.faces[1]
    wall_1 = room.faces[2]
    wall_0_ph = wall_0.properties.ph
    wall_0_ph.opaque_shading_factor = 0.0
    wall_0_ph.id_num = 5
    wall_1.properties.ph.opaque_shading_factor = 0.5
    model.properties.ph.team.designer.name = "Original Designer"

    data = model.to_dict()
    data["properties"]["ph"]["team"]["designer"]["name"] = "Changed Designer"
    data["rooms"][0]["properties"]["ph"]["specific_heat_capacity"] = "3-MASSIVE"
    data["rooms"][0]["faces"][1]["properties"]["ph"]["opaque_shading_factor"] = 0.7
    data["rooms"][0]["faces"][1]["properties"]["ph"]["id_num"] = 99
    data["rooms"][0]["faces"][2]["properties"]["ph"]["opaque_shading_factor"] = -1.0

    with pytest.raises(ValueError, match="opaque_shading_factor"):
        model.properties.ph.apply_properties_from_dict(data)

    # -- Zero partial mutations on Model, Room, or earlier Face (including held ph reference)
    assert model.properties.ph.team.designer.name == "Original Designer"
    assert room.properties.ph.specific_heat_capacity.value == "1-LIGHTWEIGHT"
    assert wall_0_ph.opaque_shading_factor == 0.0
    assert wall_0_ph.id_num == 5
    assert wall_1.properties.ph.opaque_shading_factor == 0.5


# -----------------------------------------------------------------------------
# -- Nested Apertures, Doors, Shades, and Orphaned Geometry


def test_swapped_wall_with_aperture_and_shade_rejected_without_mutating_children():
    model, room = _box_model()
    front = room.faces[1]
    right = room.faces[2]
    front.apertures_by_ratio(0.3)
    right.apertures_by_ratio(0.3)
    front_ap = front.apertures[0]
    right_ap = right.apertures[0]
    front_shd = Shade("Front_Overhang", _rect(2.5))
    right_shd = Shade("Right_Overhang", _rect(2.8))
    front.add_outdoor_shade(front_shd)
    right.add_outdoor_shade(right_shd)

    front.properties.ph.id_num = 10
    front_ap.properties.ph.id_num = 11
    front_ap.properties.ph.variant_type = "FrontWin"
    front_shd.properties.ph.id_num = 12
    right.properties.ph.id_num = 20
    right_ap.properties.ph.id_num = 21
    right_shd.properties.ph.id_num = 22

    # -- Swap the two walls (carrying their Apertures and Shades)
    data = model.to_dict()
    data["rooms"][0]["faces"][1], data["rooms"][0]["faces"][2] = (
        data["rooms"][0]["faces"][2],
        data["rooms"][0]["faces"][1],
    )
    with pytest.raises(ValueError, match=front.identifier):
        model.properties.ph.apply_properties_from_dict(data)

    assert front.properties.ph.id_num == 10
    assert front_ap.properties.ph.id_num == 11
    assert front_ap.properties.ph.variant_type == "FrontWin"
    assert front_shd.properties.ph.id_num == 12
    assert right.properties.ph.id_num == 20
    assert right_ap.properties.ph.id_num == 21
    assert right_shd.properties.ph.id_num == 22

    # -- Keep walls in order, swap Apertures between front and right walls
    data_swapped_aps = model.to_dict()
    data_swapped_aps["rooms"][0]["faces"][1]["apertures"], data_swapped_aps["rooms"][0]["faces"][2]["apertures"] = (
        data_swapped_aps["rooms"][0]["faces"][2]["apertures"],
        data_swapped_aps["rooms"][0]["faces"][1]["apertures"],
    )
    with pytest.raises(ValueError, match=front_ap.identifier):
        model.properties.ph.apply_properties_from_dict(data_swapped_aps)

    assert front_ap.properties.ph.variant_type == "FrontWin"
    assert right_ap.properties.ph.id_num == 21


def test_orphaned_faces_doors_shades_and_shade_meshes():
    model, room = _box_model()
    orph_face_1 = Face("Orph_Face_1", _rect(5.0))
    orph_face_1.add_outdoor_shade(Shade("Orph_Face_1_Shd", _rect(5.5)))
    orph_face_1.apertures_by_ratio(0.25)
    orph_face_2 = Face("Orph_Face_2", _rect(6.0))
    orph_ap = Aperture("Orph_Ap", _rect(7.0))
    orph_ap.add_outdoor_shade(Shade("Orph_Ap_Shd", _rect(7.5)))
    orph_dr = Door("Orph_Dr", _vertical_rect(0.0, 10.0, 0.0))
    orph_dr.add_outdoor_shade(Shade("Orph_Dr_Shd", _rect(8.0)))
    orph_shd_1 = Shade("Orph_Shd_1", _rect(9.0))
    orph_shd_2 = Shade("Orph_Shd_2", _rect(9.5))
    mesh = ShadeMesh("Context_Mesh", Mesh3D([Point3D(0, 0, 10), Point3D(1, 0, 10), Point3D(1, 1, 10)], [(0, 1, 2)]))

    full_model = Model(
        "Full_Model",
        [room],
        orphaned_faces=[orph_face_1, orph_face_2],
        orphaned_apertures=[orph_ap],
        orphaned_doors=[orph_dr],
        orphaned_shades=[orph_shd_1, orph_shd_2],
        shade_meshes=[mesh],
    )
    orph_face_1.properties.ph.opaque_shading_factor = 0.2
    orph_face_2.properties.ph.opaque_shading_factor = 0.8
    orph_dr.properties.ph.is_exterior_door = False
    orph_shd_1.properties.ph.id_num = 31

    # -- Aligned apply succeeds even when shade_meshes are present
    aligned = full_model.to_dict()
    full_model.properties.ph.apply_properties_from_dict(aligned)
    assert orph_face_1.properties.ph.opaque_shading_factor == 0.2
    assert orph_dr.properties.ph.is_exterior_door is False
    assert orph_shd_1.properties.ph.id_num == 31

    # -- Swapped orphaned Faces rejected before mutation
    swapped_orph = copy.deepcopy(aligned)
    swapped_orph["orphaned_faces"][0], swapped_orph["orphaned_faces"][1] = (
        swapped_orph["orphaned_faces"][1],
        swapped_orph["orphaned_faces"][0],
    )
    with pytest.raises(ValueError, match="Orph_Face_1"):
        full_model.properties.ph.apply_properties_from_dict(swapped_orph)
    assert orph_face_1.properties.ph.opaque_shading_factor == 0.2
    assert orph_face_2.properties.ph.opaque_shading_factor == 0.8

    # -- Moving a Room's last Face to the front of orphaned_faces preserves flat Model.faces order
    # -- but changes container ownership: must still be rejected!
    moved_to_orphaned = copy.deepcopy(aligned)
    moved_face = moved_to_orphaned["rooms"][0]["faces"].pop()
    moved_to_orphaned["orphaned_faces"].insert(0, moved_face)
    with pytest.raises(ValueError, match=moved_face["identifier"]):
        full_model.properties.ph.apply_properties_from_dict(moved_to_orphaned)


def test_outdoor_vs_indoor_shade_swap_rejected():
    model, room = _box_model()
    out_shd = Shade("Out_Shade", _rect(4.0))
    in_shd = Shade("In_Shade", _rect(4.5))
    room.faces[1].add_outdoor_shade(out_shd)
    room.faces[1].add_indoor_shade(in_shd)
    out_shd.properties.ph.id_num = 1
    in_shd.properties.ph.id_num = 2

    data = model.to_dict()
    face_data = data["rooms"][0]["faces"][1]
    face_data["outdoor_shades"], face_data["indoor_shades"] = (
        face_data["indoor_shades"],
        face_data["outdoor_shades"],
    )

    with pytest.raises(ValueError, match="Out_Shade"):
        model.properties.ph.apply_properties_from_dict(data)
    assert out_shd.properties.ph.id_num == 1
    assert in_shd.properties.ph.id_num == 2


# -----------------------------------------------------------------------------
# -- Missing, Duplicate, and Count-Mismatched Identifiers


@pytest.mark.parametrize("bad_id", ["<DELETE>", None, "", "   ", 123])
@pytest.mark.parametrize("target", ["room", "face", "aperture", "door", "shade"])
def test_missing_or_non_text_identifier_rejected_before_mutation(target, bad_id):
    model, room = _box_model()
    wall = room.faces[1]
    wall.apertures_by_ratio(0.2)
    wall.add_door(Door("Wall_Door", _vertical_rect(3.0, 0.0, 0.0)))
    wall.add_outdoor_shade(Shade("Wall_Shade", _rect(2.5)))

    wall.properties.ph.id_num = 42
    model.properties.ph.team.designer.name = "Keep Me"

    data = model.to_dict()
    data["properties"]["ph"]["team"]["designer"]["name"] = "Should Not Apply"
    face_dict = data["rooms"][0]["faces"][1]
    record_map = {
        "room": data["rooms"][0],
        "face": face_dict,
        "aperture": face_dict["apertures"][0],
        "door": face_dict["doors"][0],
        "shade": face_dict["outdoor_shades"][0],
    }
    rec = record_map[target]
    if bad_id == "<DELETE>":
        del rec["identifier"]
    else:
        rec["identifier"] = bad_id

    with pytest.raises(ValueError, match="identifier"):
        model.properties.ph.apply_properties_from_dict(data)

    assert model.properties.ph.team.designer.name == "Keep Me"
    assert wall.properties.ph.id_num == 42


def test_duplicate_identifier_in_dict_rejected_before_mutation():
    model, room = _box_model()
    room.faces[1].properties.ph.id_num = 7
    data = model.to_dict()
    data["rooms"][0]["faces"][1]["properties"]["ph"] = {"type": "FacePhPropertiesAbridged", "id_num": 99}
    data["rooms"][0]["faces"][2]["identifier"] = data["rooms"][0]["faces"][1]["identifier"]

    with pytest.raises(ValueError, match="duplicate"):
        model.properties.ph.apply_properties_from_dict(data)

    assert room.faces[1].properties.ph.id_num == 7


def test_duplicate_identifier_on_host_and_dict_rejected_in_place_but_loads_fresh():
    """Fresh Model.from_dict preserves legacy duplicate-ID files; direct in-place apply rejects them."""
    f1 = Face("Dup_Face", _rect(1.0))
    f2 = Face("Dup_Face", _rect(2.0))
    f1.properties.ph.opaque_shading_factor = 0.2
    f2.properties.ph.opaque_shading_factor = 0.8
    model = Model("Dup_Model", orphaned_faces=[f1, f2])

    data = model.to_dict()
    fresh = Model.from_dict(data)
    assert [f.properties.ph.opaque_shading_factor for f in fresh.orphaned_faces] == [0.2, 0.8]

    swapped = copy.deepcopy(data)
    swapped["orphaned_faces"][0], swapped["orphaned_faces"][1] = (
        swapped["orphaned_faces"][1],
        swapped["orphaned_faces"][0],
    )
    with pytest.raises(ValueError, match=r"duplicate.*Dup_Face.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(swapped)

    assert f1.properties.ph.opaque_shading_factor == 0.2
    assert f2.properties.ph.opaque_shading_factor == 0.8


def test_duplicate_room_identifiers_load_fresh_but_rejected_in_place():
    rm_1 = Room.from_box("Dup_Room", 5, 5, 3, origin=Point3D(0, 0, 0))
    rm_2 = Room.from_box("Dup_Room", 5, 5, 3, origin=Point3D(10, 0, 0))
    rm_1.properties.ph.specific_heat_capacity = PhSpecificHeatCapacity("2-MIXED")
    rm_2.properties.ph.specific_heat_capacity = PhSpecificHeatCapacity("3-MASSIVE")
    model = Model("Dup_Rooms", [rm_1, rm_2])

    data = model.to_dict()
    fresh = Model.from_dict(data)
    assert [r.properties.ph.specific_heat_capacity.value for r in fresh.rooms] == ["2-MIXED", "3-MASSIVE"]

    with pytest.raises(ValueError, match=r"duplicate.*Dup_Room.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(data)


def test_same_id_faces_across_rooms_load_fresh_but_rejected_in_place():
    """Two distinct Rooms sharing local Face IDs load via Model.from_dict, but cannot swap in place."""
    rm_a = Room.from_box("A", 5, 5, 3)
    rm_b = Room.from_dict(rm_a.to_dict())
    rm_b.identifier = "B"
    rm_a.faces[1].properties.ph.opaque_shading_factor = 0.2
    rm_b.faces[1].properties.ph.opaque_shading_factor = 0.8
    model = Model("Two_Renamed_Rooms", [rm_a, rm_b])

    data = model.to_dict()
    restored = Model.from_dict(data)
    assert restored.rooms[0].faces[1].properties.ph.opaque_shading_factor == 0.2
    assert restored.rooms[1].faces[1].properties.ph.opaque_shading_factor == 0.8

    # -- Swapping the same-ID Face records between Rooms is rejected before mutating either live Face
    swapped = copy.deepcopy(data)
    swapped["rooms"][0]["faces"][1], swapped["rooms"][1]["faces"][1] = (
        swapped["rooms"][1]["faces"][1],
        swapped["rooms"][0]["faces"][1],
    )
    with pytest.raises(ValueError, match=r"duplicate.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(swapped)
    assert rm_a.faces[1].properties.ph.opaque_shading_factor == 0.2
    assert rm_b.faces[1].properties.ph.opaque_shading_factor == 0.8


def test_wrong_record_type_with_matching_identifier_rejected_before_mutation():
    """Substituting a Shade dict with the same identifier for an orphaned Face must be rejected."""
    orph_face = Face("Shared_ID", _rect(5.0))
    orph_face.properties.ph.opaque_shading_factor = 0.3
    model = Model("Type_Check_Model", orphaned_faces=[orph_face])

    shade = Shade("Shared_ID", _rect(5.0))
    shade.properties.ph.id_num = 99
    data = model.to_dict()
    data["orphaned_faces"][0] = shade.to_dict(abridged=True)

    with pytest.raises(ValueError, match=r"Face.*Shade.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(data)

    assert orph_face.properties.ph.opaque_shading_factor == 0.3
    assert orph_face.properties.ph.id_num == 0


def test_rejected_preflight_does_not_lazily_initialize_room_ph_properties():
    """A rejected apply must not attach _ph to an untouched live Room."""
    rm_live = Room.from_box("Fresh_Room", 5, 5, 3)
    live_model = Model("Live_Model", [rm_live])
    assert rm_live.properties._ph is None

    source_room = Room.from_box("Fresh_Room", 5, 5, 3)
    source_model = Model("Live_Model", [source_room])
    data = source_model.to_dict()
    data["rooms"][0]["faces"][1]["properties"]["ph"] = {
        "type": "FacePhPropertiesAbridged",
        "opaque_shading_factor": -1.0,
    }

    with pytest.raises(ValueError, match="opaque_shading_factor"):
        live_model.properties.ph.apply_properties_from_dict(data)

    assert rm_live.properties._ph is None


def test_ph_only_model_null_rooms_and_non_dict_room_diagnostics():
    """PH-only dict with rooms=None loads cleanly; non-dict room raises alignment ValueError, not AttributeError."""
    empty_model = Model("Empty_Model")
    empty_data = empty_model.to_dict(included_prop=["ph"])
    empty_data["rooms"] = None
    empty_model.properties.ph.apply_properties_from_dict(empty_data)

    box_model, _ = _box_model()
    ph_only = box_model.to_dict(included_prop=["ph"])
    ph_only["rooms"] = ["not-a-dict"]
    with pytest.raises(ValueError, match=r"Room dictionary.*Model\.from_dict"):
        box_model.properties.ph.apply_properties_from_dict(ph_only)


def test_tuple_rooms_still_trigger_missing_extension_check():
    """Tuple-valued rooms must not bypass check_links_have_their_model_extension."""
    model, _ = _box_model()
    data = model.to_dict()
    del data["properties"]["ph"]
    data["rooms"] = tuple(data["rooms"])

    with pytest.raises(Exception, match="no 'ph' properties"):
        Model.from_dict(data)


def test_fresh_load_exemption_does_not_leak_to_separate_live_model(monkeypatch):
    """A sibling extension applying the same dict to another live Model during Model.from_dict stays strict."""
    from honeybee.properties import ModelProperties

    f1 = Face("Dup_Face", _rect(1.0))
    f2 = Face("Dup_Face", _rect(2.0))
    f1.properties.ph.opaque_shading_factor = 0.2
    f2.properties.ph.opaque_shading_factor = 0.8
    live_model = Model("Live_Dup", orphaned_faces=[f1, f2])

    swapped = live_model.to_dict()
    swapped["orphaned_faces"][0], swapped["orphaned_faces"][1] = (
        swapped["orphaned_faces"][1],
        swapped["orphaned_faces"][0],
    )
    swapped["properties"]["aa_probe"] = {"type": "Probe"}

    class _SiblingProbe(object):
        def apply_properties_from_dict(self, incoming):
            with pytest.raises(ValueError, match=r"duplicate.*Dup_Face"):
                live_model.properties.ph.apply_properties_from_dict(incoming)

    monkeypatch.setattr(ModelProperties, "aa_probe", property(lambda self: _SiblingProbe()), raising=False)

    fresh = Model.from_dict(swapped)
    assert [f.properties.ph.opaque_shading_factor for f in fresh.orphaned_faces] == [0.8, 0.2]
    assert [f.properties.ph.opaque_shading_factor for f in live_model.orphaned_faces] == [0.2, 0.8]


def test_count_mismatch_missing_or_extra_face_rejected_before_mutation():
    model, room = _box_model()
    room.faces[0].properties.ph.id_num = 5
    data = model.to_dict()

    # -- Fewer faces in dict
    fewer = copy.deepcopy(data)
    dropped = fewer["rooms"][0]["faces"].pop()
    fewer["rooms"][0]["faces"][0]["properties"]["ph"] = {"type": "FacePhPropertiesAbridged", "id_num": 88}
    with pytest.raises(ValueError, match=dropped["identifier"]):
        model.properties.ph.apply_properties_from_dict(fewer)
    assert room.faces[0].properties.ph.id_num == 5

    # -- Extra face in dict
    extra = copy.deepcopy(data)
    extra_face = copy.deepcopy(extra["rooms"][0]["faces"][0])
    extra_face["identifier"] = "Extra_Face"
    extra["rooms"][0]["faces"].append(extra_face)
    extra["rooms"][0]["faces"][0]["properties"]["ph"] = {"type": "FacePhPropertiesAbridged", "id_num": 88}
    with pytest.raises(ValueError, match="Extra_Face"):
        model.properties.ph.apply_properties_from_dict(extra)
    assert room.faces[0].properties.ph.id_num == 5


# -----------------------------------------------------------------------------
# -- Preflight Atomicity Across Rooms, Apertures, Segments, and Legacy Equipment


def test_invalid_second_room_preserves_first_room_and_unmigrated_legacy_equipment():
    rm_0 = Room.from_box("Room_0", 5, 5, 3, origin=Point3D(0, 0, 0))
    rm_1 = Room.from_box("Room_1", 5, 5, 3, origin=Point3D(10, 0, 0))
    rm_0.properties.ph.specific_heat_capacity = PhSpecificHeatCapacity("2-MIXED")

    # -- Attach legacy equipment on Room_0 to ensure migration does not run before validation passes
    ee = rm_0.properties.energy.electric_equipment
    if ee is None:
        from honeybee_energy.lib.schedules import always_on

        ee = ElectricEquipment("Test_EE", 5.0, always_on)
        rm_0.properties.energy.electric_equipment = ee
    else:
        ee = ee.duplicate()
        rm_0.properties.energy.electric_equipment = ee
    legacy_dev = PhDishwasher()
    ee.properties.ph._legacy_equipment[legacy_dev.identifier] = legacy_dev
    initial_process_count = len(rm_0.properties.energy.process_loads)

    model = Model("Two_Rooms", [rm_0, rm_1])
    data = model.to_dict()
    data["rooms"][0]["properties"]["ph"]["specific_heat_capacity"] = "3-MASSIVE"
    data["rooms"][1]["properties"]["ph"]["specific_heat_capacity"] = 4  # invalid placeholder

    with pytest.raises(enumerables.ValueNotAllowedError):
        model.properties.ph.apply_properties_from_dict(data)

    assert rm_0.properties.ph.specific_heat_capacity.value == "2-MIXED"
    assert len(rm_0.properties.energy.process_loads) == initial_process_count
    assert legacy_dev.identifier in rm_0.properties.energy.electric_equipment.properties.ph._legacy_equipment


def test_invalid_aperture_install_types_leaves_earlier_objects_untouched():
    model, room = _box_model()
    room.faces[1].apertures_by_ratio(0.3)
    room.faces[2].apertures_by_ratio(0.3)
    ap_0 = room.faces[1].apertures[0]
    ap_1 = room.faces[2].apertures[0]
    ap_0.properties.ph.variant_type = "Original"

    data = model.to_dict()
    data["rooms"][0]["faces"][1]["properties"]["ph"] = {
        "type": "FacePhPropertiesAbridged",
        "id_num": 9,
        "opaque_shading_factor": 0.3,
    }
    data["rooms"][0]["faces"][1]["apertures"][0]["properties"]["ph"]["variant_type"] = "Modified"
    data["rooms"][0]["faces"][2]["apertures"][0]["properties"]["ph"]["install_types"] = {"top": "not-a-dict"}

    with pytest.raises((TypeError, ValueError, AttributeError)):
        model.properties.ph.apply_properties_from_dict(data)

    assert room.faces[1].properties.ph.id_num == 0
    assert room.faces[1].properties.ph.opaque_shading_factor is None
    assert ap_0.properties.ph.variant_type == "Original"
    assert ap_1.properties.ph.install_types.any_assigned is False


def test_invalid_non_dict_ph_block_rejected_before_mutation():
    model, room = _box_model()
    room.faces[0].properties.ph.id_num = 3
    data = model.to_dict()
    data["rooms"][0]["faces"][0]["properties"]["ph"] = {"type": "FacePhPropertiesAbridged", "id_num": 99}
    data["rooms"][0]["faces"][1]["properties"]["ph"] = "corrupt"

    with pytest.raises(ValueError, match="properties.ph"):
        model.properties.ph.apply_properties_from_dict(data)

    assert room.faces[0].properties.ph.id_num == 3


# -----------------------------------------------------------------------------
# -- Preserved Behavior: Aligned In-Place Apply, Blank Resets, Shared Links, Spaces


def test_aligned_in_place_apply_replaces_spaces_preserves_shared_links_and_resets_blanks():
    seg = BldgSegment()
    seg.display_name = "Shared_Seg"
    seg_ro = seg.as_read_only()

    tb = PhThermalBridge(
        _identifier="tb_shared", _geometry=LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(1, 0, 0))
    )
    tbs = ThermalBridgeCollection([tb])

    slab = PhSlabOnGrade()
    slab.identifier = "slab_shared"
    slab_ro = slab.as_read_only()

    rm_0 = Room.from_box("Room_0", 5, 5, 3, origin=Point3D(0, 0, 0))
    rm_1 = Room.from_box("Room_1", 5, 5, 3, origin=Point3D(10, 0, 0))
    rm_0.faces[1].apertures_by_ratio(0.25)
    rm_0.faces[1].add_door(Door("Door_0", _vertical_rect(3.0, 0.0, 0.0)))
    rm_0.faces[1].add_outdoor_shade(Shade("Shade_0", _rect(2.5)))
    for rm in (rm_0, rm_1):
        rm.properties.ph.ph_bldg_segment = seg_ro
        rm.properties.ph.thermal_bridges = tbs
        rm.properties.ph.ph_foundations = [slab_ro]
        rm.properties.ph.add_new_space(_make_space("Sp_" + rm.identifier, host=rm))

    model = Model("Shared_Model", [rm_0, rm_1])
    clean_dict = model.to_dict()

    # -- Mutate the live Model in place before re-applying clean_dict
    face_ph = rm_0.faces[1].properties.ph
    face_ph.id_num = 77
    face_ph.opaque_shading_factor = 0.25
    rm_0.faces[1].shades[0].properties.ph.id_num = 88
    ap_ph = rm_0.faces[1].apertures[0].properties.ph
    ap_ph.shading_dimensions = ShadingDimensions()
    ap_ph.shading_dimensions.d_over = 0.5
    ap_ph.install_types.top = _install_type("Head", 0.04)
    rm_0.faces[1].doors[0].properties.ph.is_exterior_door = False
    rm_0.properties.ph.add_new_space(_make_space("Extra_Space", host=rm_0))
    assert len(rm_0.properties.ph.spaces) == 2

    model.properties.ph.apply_properties_from_dict(clean_dict)

    # -- Spaces replaced cleanly (not doubled or appended)
    assert [sp.name for sp in rm_0.properties.ph.spaces] == ["Sp_Room_0"]
    assert [sp.name for sp in rm_1.properties.ph.spaces] == ["Sp_Room_1"]

    # -- Shared read-only links preserved across Rooms
    assert rm_0.properties.ph.ph_bldg_segment is rm_1.properties.ph.ph_bldg_segment
    assert rm_0.properties.ph.ph_bldg_segment.identifier == seg.identifier
    assert rm_0.properties.ph.thermal_bridges is rm_1.properties.ph.thermal_bridges
    assert rm_0.properties.ph.ph_foundations[0] is rm_1.properties.ph.ph_foundations[0]

    # -- Blank Face/Shade/Aperture/Door properties reset in place on held references
    assert face_ph.id_num == 0
    assert face_ph.opaque_shading_factor is None
    assert rm_0.faces[1].shades[0].properties.ph.id_num == 0
    assert ap_ph.shading_dimensions is None
    assert ap_ph.install_types.any_assigned is False
    assert rm_0.faces[1].doors[0].properties.ph.is_exterior_door is True


def test_direct_room_apply_properties_from_dict_is_atomic_and_replaces_spaces():
    orig_seg = BldgSegment()
    orig_seg.display_name = "Original_Seg"
    orig_seg = orig_seg.as_read_only()
    new_seg = BldgSegment()
    new_seg.display_name = "Replacement_Seg"
    new_seg = new_seg.as_read_only()

    room = Room.from_box("Direct_Room", 5, 5, 3)
    room.properties.ph.ph_bldg_segment = orig_seg
    room.properties.ph.add_new_space(_make_space("Old_Space", host=room))
    room.properties.ph.specific_heat_capacity = PhSpecificHeatCapacity("2-MIXED")

    # -- Failure on missing Building Segment leaves existing properties untouched
    with pytest.raises(ValueError, match="missing"):
        room.properties.ph.apply_properties_from_dict(
            {"ph_bldg_segment_id": "missing", "specific_heat_capacity": "3-MASSIVE", "spaces": []},
            bldg_segments={},
        )
    assert room.properties.ph.ph_bldg_segment is orig_seg
    assert room.properties.ph.specific_heat_capacity.value == "2-MIXED"
    assert [sp.name for sp in room.properties.ph.spaces] == ["Old_Space"]

    # -- Failure while parsing a second PH Space leaves original segment, heat capacity, and Spaces untouched
    valid_space = _make_space("Valid_New_Space", host=room).to_dict()
    malformed_space = {"name": "Broken_Space"}  # missing required Space keys
    with pytest.raises(KeyError):
        room.properties.ph.apply_properties_from_dict(
            {
                "ph_bldg_segment_id": new_seg.identifier,
                "specific_heat_capacity": "3-MASSIVE",
                "spaces": [valid_space, malformed_space],
            },
            bldg_segments={new_seg.identifier: new_seg},
        )
    assert room.properties.ph.ph_bldg_segment is orig_seg
    assert room.properties.ph.specific_heat_capacity.value == "2-MIXED"
    assert [sp.name for sp in room.properties.ph.spaces] == ["Old_Space"]

    # -- Valid dict replaces segment, heat capacity, and spaces cleanly
    new_space = _make_space("New_Space", host=room)
    room.properties.ph.apply_properties_from_dict(
        {
            "ph_bldg_segment_id": new_seg.identifier,
            "specific_heat_capacity": "3-MASSIVE",
            "spaces": [new_space.to_dict()],
        },
        bldg_segments={new_seg.identifier: new_seg},
    )
    assert room.properties.ph.ph_bldg_segment is new_seg
    assert room.properties.ph.specific_heat_capacity.value == "3-MASSIVE"
    assert [sp.name for sp in room.properties.ph.spaces] == ["New_Space"]


def test_large_model_round_trip_and_aligned_apply():
    """Verify aligned loading and in-place apply scale cleanly on a 100-Room synthetic model."""
    seg = BldgSegment().as_read_only()
    rooms = []
    for i in range(100):
        rm = Room.from_box("R_{}".format(i), 4, 4, 3, origin=Point3D(i * 5, 0, 0))
        rm.properties.ph.ph_bldg_segment = seg
        rm.faces[1].apertures_by_ratio(0.25)
        rm.faces[1].properties.ph.opaque_shading_factor = (i % 10) / 10.0
        rm.faces[1].add_outdoor_shade(Shade("Shd_{}".format(i), _rect(2.5, x=i * 5)))
        rooms.append(rm)
    model = Model("Large_Model", rooms)
    data = model.to_dict()

    loaded = Model.from_dict(data)
    assert len(loaded.rooms) == 100
    assert len(loaded.faces) == 600
    assert len(loaded.apertures) == 100
    assert len(loaded.shades) == 100
    assert loaded.rooms[0].properties.ph.ph_bldg_segment is loaded.rooms[99].properties.ph.ph_bldg_segment
    assert loaded.rooms[37].faces[1].properties.ph.opaque_shading_factor == 0.7

    # -- Aligned in-place re-apply works cleanly
    loaded.rooms[37].faces[1].properties.ph.opaque_shading_factor = 0.0
    loaded.properties.ph.apply_properties_from_dict(data)
    assert loaded.rooms[37].faces[1].properties.ph.opaque_shading_factor == 0.7


def test_swapped_walls_id_num_only_rejected_before_changing_host():
    """Swapped walls are rejected even when only id_num is set (no opaque_shading_factor)."""
    model, room = _box_model()
    front = room.faces[1]
    right = room.faces[2]
    front.properties.ph.id_num = 7

    data = model.to_dict()
    data["rooms"][0]["faces"][1], data["rooms"][0]["faces"][2] = (
        data["rooms"][0]["faces"][2],
        data["rooms"][0]["faces"][1],
    )

    with pytest.raises(ValueError, match=front.identifier):
        model.properties.ph.apply_properties_from_dict(data)

    assert front.properties.ph.id_num == 7
    assert right.properties.ph.id_num == 0


def test_swapped_rooms_with_distinct_segments_rejected_before_mutation():
    seg_a = BldgSegment()
    seg_a.display_name = "Seg_A"
    seg_b = BldgSegment()
    seg_b.display_name = "Seg_B"
    rm_0 = Room.from_box("Room_A", 5, 5, 3, origin=Point3D(0, 0, 0))
    rm_1 = Room.from_box("Room_B", 5, 5, 3, origin=Point3D(10, 0, 0))
    rm_0.properties.ph.ph_bldg_segment = seg_a.as_read_only()
    rm_1.properties.ph.ph_bldg_segment = seg_b.as_read_only()
    model = Model("Two_Segs", [rm_0, rm_1])

    data = model.to_dict()
    data["rooms"][0], data["rooms"][1] = data["rooms"][1], data["rooms"][0]

    with pytest.raises(ValueError, match="Room_A"):
        model.properties.ph.apply_properties_from_dict(data)

    assert rm_0.properties.ph.ph_bldg_segment.display_name == "Seg_A"
    assert rm_1.properties.ph.ph_bldg_segment.display_name == "Seg_B"


def test_missing_bldg_segment_link_on_second_room_leaves_first_room_and_team_untouched():
    rm_0 = Room.from_box("Room_0", 5, 5, 3, origin=Point3D(0, 0, 0))
    rm_1 = Room.from_box("Room_1", 5, 5, 3, origin=Point3D(10, 0, 0))
    model = Model("Missing_Seg", [rm_0, rm_1])
    model.properties.ph.team.designer.name = "Original"

    data = model.to_dict()
    data["properties"]["ph"]["team"]["designer"]["name"] = "Updated"
    data["rooms"][0]["properties"]["ph"]["specific_heat_capacity"] = "3-MASSIVE"
    data["rooms"][1]["properties"]["ph"]["ph_bldg_segment_id"] = "nonexistent_segment"

    with pytest.raises(ValueError, match="nonexistent_segment"):
        model.properties.ph.apply_properties_from_dict(data)

    assert model.properties.ph.team.designer.name == "Original"
    assert rm_0.properties.ph.specific_heat_capacity.value == "1-LIGHTWEIGHT"


def test_invalid_top_level_or_container_inputs_raise_value_error():
    from honeybee_ph.properties.model import ModelPhProperties

    model, room = _box_model()
    with pytest.raises(ValueError, match="host Model"):
        ModelPhProperties(None).apply_properties_from_dict(model.to_dict())

    with pytest.raises(ValueError, match="Model dictionary"):
        model.properties.ph.apply_properties_from_dict({"type": "Room"})

    no_ph = model.to_dict()
    del no_ph["properties"]["ph"]
    with pytest.raises(ValueError, match="ModelPhProperties"):
        model.properties.ph.apply_properties_from_dict(no_ph)

    bad_faces = model.to_dict()
    bad_faces["rooms"][0]["faces"] = "not-a-list"
    with pytest.raises(ValueError, match=r"list of Face dictionaries.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(bad_faces)

    bad_face_elem = model.to_dict()
    bad_face_elem["rooms"][0]["faces"][0] = "not-a-dict"
    with pytest.raises(ValueError, match=r"Face dictionary.*Model\.from_dict"):
        model.properties.ph.apply_properties_from_dict(bad_face_elem)

    bad_props = model.to_dict()
    bad_props["rooms"][0]["faces"][0]["properties"] = "not-a-dict"
    with pytest.raises(ValueError, match="properties"):
        model.properties.ph.apply_properties_from_dict(bad_props)


# -----------------------------------------------------------------------------
# -- Typed Deserialization Preflight Validation (Issue #301)


@pytest.mark.parametrize(
    "patch, match",
    [
        ({"is_exterior_door": "false"}, "is_exterior_door"),
        ({"is_exterior_door": 0}, "is_exterior_door"),
        ({"id_num": "7"}, "id_num"),
        ({"id_num": True}, "id_num"),
    ],
)
def test_preflight_rejects_malformed_door_without_mutating_live_model(patch, match):
    model, room = _box_model()
    d0 = Door("Door_0", _vertical_rect(1.0, 0.0, 0.0))
    d1 = Door("Door_1", _vertical_rect(3.0, 0.0, 0.0))
    room.faces[1].add_doors([d0, d1])
    d0.properties.ph.is_exterior_door = True
    d1.properties.ph.is_exterior_door = False
    room.faces[1].properties.ph.opaque_shading_factor = 0.2
    model.properties.ph.team.designer.name = "Original Designer"

    data = model.to_dict()
    data["properties"]["ph"]["team"]["designer"]["name"] = "Updated Designer"
    data["rooms"][0]["faces"][1]["properties"]["ph"]["opaque_shading_factor"] = 0.8
    data["rooms"][0]["faces"][1]["doors"][0]["properties"]["ph"]["is_exterior_door"] = False
    data["rooms"][0]["faces"][1]["doors"][1]["properties"]["ph"].update(patch)

    with pytest.raises(ValueError, match=match):
        model.properties.ph.apply_properties_from_dict(data)

    assert model.properties.ph.team.designer.name == "Original Designer"
    assert room.faces[1].properties.ph.opaque_shading_factor == 0.2
    assert d0.properties.ph.is_exterior_door is True
    assert d1.properties.ph.is_exterior_door is False


@pytest.mark.parametrize(
    "patch, match",
    [
        ({"winter_shading_factor": [0.5]}, "winter_shading_factor"),
        ({"summer_shading_factor": "0.5"}, "summer_shading_factor"),
        ({"install_depth": [0.1]}, "install_depth"),
        ({"install_depth": 10**400}, "install_depth"),
        ({"default_monthly_shading_correction_factor": True}, "default_monthly_shading_correction_factor"),
        ({"variant_type": 42}, "variant_type"),
        ({"shading_dims": []}, "shading_dims"),
        ({"shading_dims": {"d_over": "bad"}}, "d_over"),
        ({"install_types": []}, "install_types"),
        ({"install_types": {"top": {"psi_install": "bad"}}}, "psi_install"),
    ],
)
def test_preflight_rejects_malformed_aperture_without_mutating_live_model(patch, match):
    model, room = _box_model()
    room.faces[1].apertures_by_ratio(0.25)
    room.faces[2].apertures_by_ratio(0.25)
    ap_0 = room.faces[1].apertures[0]
    ap_1 = room.faces[2].apertures[0]
    ap_0.properties.ph.winter_shading_factor = 0.5
    ap_1.properties.ph.install_depth = 0.15
    model.properties.ph.team.designer.name = "Original Designer"

    data = model.to_dict()
    data["properties"]["ph"]["team"]["designer"]["name"] = "Updated Designer"
    data["rooms"][0]["faces"][1]["apertures"][0]["properties"]["ph"]["winter_shading_factor"] = 0.9
    data["rooms"][0]["faces"][2]["apertures"][0]["properties"]["ph"].update(patch)

    with pytest.raises(ValueError, match=match):
        model.properties.ph.apply_properties_from_dict(data)

    assert model.properties.ph.team.designer.name == "Original Designer"
    assert ap_0.properties.ph.winter_shading_factor == 0.5
    assert ap_1.properties.ph.install_depth == 0.15


@pytest.mark.parametrize(
    "team_override, match",
    [
        ("not-a-dict", "ProjectTeam"),
        ({"owner_is_client": "false"}, "owner_is_client"),
        ({"year_constructed": "2020"}, "year_constructed"),
        ({"year_constructed": -5}, "year_constructed"),
        ({"project_name": 999}, "project_name"),
        ({"customer": "not-a-dict"}, "customer"),
        ({"designer": {"name": ["Bad"]}}, "name"),
    ],
)
def test_preflight_rejects_malformed_project_team_without_mutating_live_model(team_override, match):
    model, room = _box_model()
    room.faces[1].properties.ph.opaque_shading_factor = 0.25
    model.properties.ph.team.project_name = "Original Project"
    model.properties.ph.team.owner_is_client = False

    data = model.to_dict()
    data["rooms"][0]["faces"][1]["properties"]["ph"]["opaque_shading_factor"] = 0.75
    if isinstance(team_override, dict):
        data["properties"]["ph"]["team"].update(team_override)
    else:
        data["properties"]["ph"]["team"] = team_override

    with pytest.raises(ValueError, match=match):
        model.properties.ph.apply_properties_from_dict(data)

    assert model.properties.ph.team.project_name == "Original Project"
    assert model.properties.ph.team.owner_is_client is False
    assert room.faces[1].properties.ph.opaque_shading_factor == 0.25


def test_model_from_dict_preserves_none_seasonal_shading_factors():
    model, room = _box_model()
    room.faces[1].apertures_by_ratio(0.25)
    ap = room.faces[1].apertures[0]
    ap.properties.ph.winter_shading_factor = None
    ap.properties.ph.summer_shading_factor = None
    ap.properties.ph.shading_dimensions = ShadingDimensions()
    ap.properties.ph.shading_dimensions.d_over = 0.6

    loaded = Model.from_dict(model.to_dict())
    loaded_ap = loaded.rooms[0].faces[1].apertures[0]
    assert loaded_ap.properties.ph.winter_shading_factor is None
    assert loaded_ap.properties.ph.summer_shading_factor is None
    assert loaded_ap.properties.ph.shading_dimensions.d_over == 0.6


def test_model_ph_properties_from_dict_handles_null_and_rejects_malformed_team():
    from honeybee_ph.properties.model import ModelPhProperties

    restored = ModelPhProperties.from_dict({"type": "ModelPhProperties", "team": None}, None)
    assert restored.team is not None
    assert restored.team.identifier

    with pytest.raises(ValueError, match="ProjectTeam"):
        ModelPhProperties.from_dict({"type": "ModelPhProperties", "team": "not-a-dict"}, None)
