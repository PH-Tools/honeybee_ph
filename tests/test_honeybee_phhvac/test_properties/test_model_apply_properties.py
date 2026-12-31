# -*- coding: utf-8 -*-
# -*- Python Version: 3.10 -*-

"""Tests for safe alignment and preflight validation in ModelPhHvacProperties.apply_properties_from_dict."""

import copy

import pytest
from honeybee.aperture import Aperture
from honeybee.door import Door
from honeybee.face import Face
from honeybee.model import Model
from honeybee.room import Room
from honeybee.shade import Shade
from honeybee.shademesh import ShadeMesh
from ladybug_geometry.geometry3d import Face3D, Mesh3D, Point3D

import honeybee_ph  # noqa: F401  -- registers .properties.ph
import honeybee_phhvac  # noqa: F401  -- registers .properties.ph_hvac
from honeybee_phhvac.heat_pumps import PhHeatPumpAnnual
from honeybee_phhvac.heating import PhHeatingFossilBoiler
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from honeybee_phhvac.properties.aperture import AperturePhHvacProperties
from honeybee_phhvac.properties.door import DoorPhHvacProperties
from honeybee_phhvac.properties.face import FacePhHvacProperties
from honeybee_phhvac.properties.model import SHARED_SYSTEM_CATEGORIES, ModelPhHvacProperties
from honeybee_phhvac.properties.room import RoomPhHvacProperties
from honeybee_phhvac.properties.shade import ShadePhHvacProperties
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from honeybee_phhvac.supportive_device import PhSupportiveDevice
from honeybee_phhvac.ventilation import ExhaustVentKitchenHood, PhVentilationSystem, Ventilator

from ._v1_hbjson import as_v1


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


def _make_system(category, suffix):
    system = {
        "ventilation_systems": PhVentilationSystem,
        "heating_systems": PhHeatingFossilBoiler,
        "heat_pump_systems": PhHeatPumpAnnual,
        "exhaust_vent_devices": ExhaustVentKitchenHood,
        "supportive_devices": PhSupportiveDevice,
        "renewable_devices": PhPhotovoltaicDevice,
        "hot_water_systems": PhHotWaterSystem,
    }[category.registry_key]()
    system.identifier = "{}_{}".format(category.registry_key, suffix)
    system.display_name = "{}_{}".format(category.kind, suffix)
    if category.registry_key == "ventilation_systems":
        unit = Ventilator()
        unit.display_name = "Vent_{}".format(suffix)
        system.ventilation_unit = unit
    if category.registry_key == "hot_water_systems":
        heater = PhHvacHotWaterHeaterElectric()
        heater.display_name = "Heater_{}".format(suffix)
        system.add_heater(heater)
    return system.as_read_only()


def _serve(room, category, system):
    noun = category.registry_key[:-1]
    getattr(room.properties.ph_hvac, ("add_" if category.many else "set_") + noun)(system)


def _held_ids(room, category):
    held = getattr(room.properties.ph_hvac, category.inline_key)
    if category.many:
        return sorted(item.identifier for item in held)
    return [held.identifier] if held is not None else []


def _held_objects(room, category):
    held = getattr(room.properties.ph_hvac, category.inline_key)
    if category.many:
        return sorted(held)
    return [held] if held is not None else []


def _two_room_all_categories_model():
    rm_a = Room.from_box("Room_A", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_b = Room.from_box("Room_B", 4, 4, 3, origin=Point3D(10, 0, 0))
    rm_a.properties.ph_hvac.id_num = 1
    rm_b.properties.ph_hvac.id_num = 2
    systems_a = {}
    systems_b = {}
    for category in SHARED_SYSTEM_CATEGORIES:
        sys_a = _make_system(category, "A")
        sys_b = _make_system(category, "B")
        _serve(rm_a, category, sys_a)
        _serve(rm_b, category, sys_b)
        systems_a[category.registry_key] = sys_a
        systems_b[category.registry_key] = sys_b
    return Model("Two_Rooms_Hvac", [rm_a, rm_b]), rm_a, rm_b, systems_a, systems_b


def _box_model():
    room = Room.from_box("Box_Room", 5, 5, 3)
    return Model("Box_Model", [room]), room


# -----------------------------------------------------------------------------
# -- Issue #302 Reproductions: Reordered Rooms and Partial-Failure Rollback


def test_reordered_rooms_rejected_without_transferring_any_hvac_category():
    """Issue #302 case 1: swapped Room dicts must not transfer any shared HVAC assignment."""
    model, rm_a, rm_b, sys_a, sys_b = _two_room_all_categories_model()
    data = model.to_dict()
    data["rooms"][0], data["rooms"][1] = data["rooms"][1], data["rooms"][0]

    with pytest.raises(ValueError, match="Room_A") as exc_info:
        model.properties.ph_hvac.apply_properties_from_dict(data)

    msg = str(exc_info.value)
    assert "Room_B" in msg
    assert "Model.from_dict" in msg

    # -- Live host Rooms keep all original assignments across all 7 categories
    assert rm_a.properties.ph_hvac.id_num == 1
    assert rm_b.properties.ph_hvac.id_num == 2
    for category in SHARED_SYSTEM_CATEGORIES:
        assert _held_ids(rm_a, category) == [sys_a[category.registry_key].identifier], category.kind
        assert _held_ids(rm_b, category) == [sys_b[category.registry_key].identifier], category.kind

    # -- Fresh Model.from_dict(data) preserves every Room's assignments
    fresh = Model.from_dict(data)
    fresh_by_id = {r.identifier: r for r in fresh.rooms}
    for category in SHARED_SYSTEM_CATEGORIES:
        assert _held_ids(fresh_by_id["Room_A"], category) == [sys_a[category.registry_key].identifier], category.kind
        assert _held_ids(fresh_by_id["Room_B"], category) == [sys_b[category.registry_key].identifier], category.kind


def test_partial_failure_on_second_room_leaves_first_room_untouched():
    """Issue #302 case 2: an error on a later Room must not leave earlier Rooms mutated."""
    model, rm_a, rm_b, sys_a, sys_b = _two_room_all_categories_model()
    rm_a_hvac_ref = rm_a.properties.ph_hvac

    data = model.to_dict()
    # -- Swap system assignments between Rooms (keeping Room identifiers aligned and all registries used)
    # -- so registry resolution passes and staging fails on Room B's invalid id_num.
    data["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 99
    for category in SHARED_SYSTEM_CATEGORIES:
        if category.many:
            data["rooms"][0]["properties"]["ph_hvac"][category.link_key] = [sys_b[category.registry_key].identifier]
            data["rooms"][1]["properties"]["ph_hvac"][category.link_key] = [sys_a[category.registry_key].identifier]
        else:
            data["rooms"][0]["properties"]["ph_hvac"][category.link_key] = sys_b[category.registry_key].identifier
            data["rooms"][1]["properties"]["ph_hvac"][category.link_key] = sys_a[category.registry_key].identifier
    data["rooms"][1]["properties"]["ph_hvac"]["id_num"] = "not-an-int"

    with pytest.raises(ValueError, match="id_num"):
        model.properties.ph_hvac.apply_properties_from_dict(data)

    # -- Zero partial mutations on Room A (including held reference) or Room B
    assert rm_a_hvac_ref.id_num == 1
    assert rm_b.properties.ph_hvac.id_num == 2
    for category in SHARED_SYSTEM_CATEGORIES:
        assert _held_ids(rm_a, category) == [sys_a[category.registry_key].identifier], category.kind
        assert _held_ids(rm_b, category) == [sys_b[category.registry_key].identifier], category.kind


def test_partial_failure_on_missing_system_link_leaves_earlier_room_untouched():
    model, rm_a, rm_b, sys_a, sys_b = _two_room_all_categories_model()
    data = model.to_dict()
    data["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 77
    data["rooms"][1]["properties"]["ph_hvac"]["ventilation_system_id"] = "nonexistent_vent"

    with pytest.raises(ValueError, match="nonexistent_vent"):
        model.properties.ph_hvac.apply_properties_from_dict(data)

    assert rm_a.properties.ph_hvac.id_num == 1
    assert rm_a.properties.ph_hvac.ventilation_system.identifier == sys_a["ventilation_systems"].identifier
    assert rm_b.properties.ph_hvac.ventilation_system.identifier == sys_b["ventilation_systems"].identifier


def test_partial_failure_on_sub_object_ph_hvac_leaves_rooms_untouched():
    model, rm_a, rm_b, sys_a, _ = _two_room_all_categories_model()
    rm_a.faces[1].apertures_by_ratio(0.25)
    rm_a.faces[1].add_door(Door("Door_0", _vertical_rect(3.0, 0.0, 0.0)))
    rm_a.faces[1].add_outdoor_shade(Shade("Shade_0", _rect(2.5)))

    for target in ("face", "aperture", "door", "shade"):
        data = model.to_dict()
        data["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 55
        face_dict = data["rooms"][0]["faces"][1]
        if target == "face":
            face_dict.setdefault("properties", {})["ph_hvac"] = {"type": "WrongType"}
        elif target == "aperture":
            face_dict["apertures"][0]["properties"]["ph_hvac"] = {"type": "WrongType"}
        elif target == "door":
            face_dict["doors"][0]["properties"]["ph_hvac"] = {"type": "WrongType"}
        else:
            face_dict["outdoor_shades"][0].setdefault("properties", {})["ph_hvac"] = {"type": "WrongType"}

        with pytest.raises(ValueError, match="WrongType"):
            model.properties.ph_hvac.apply_properties_from_dict(data)

        assert rm_a.properties.ph_hvac.id_num == 1
        assert rm_a.properties.ph_hvac.ventilation_system.identifier == sys_a["ventilation_systems"].identifier


def test_rejected_preflight_does_not_lazily_initialize_room_ph_hvac():
    rm_0 = Room.from_box("Fresh_0", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_1 = Room.from_box("Fresh_1", 4, 4, 3, origin=Point3D(10, 0, 0))
    live_model = Model("Live_Model", [rm_0, rm_1])
    assert rm_0.properties._ph_hvac is None
    assert rm_1.properties._ph_hvac is None

    source_model = Model(
        "Live_Model",
        [
            Room.from_box("Fresh_0", 4, 4, 3, origin=Point3D(0, 0, 0)),
            Room.from_box("Fresh_1", 4, 4, 3, origin=Point3D(10, 0, 0)),
        ],
    )
    data = source_model.to_dict()
    data["rooms"][1]["properties"]["ph_hvac"]["id_num"] = True

    with pytest.raises(ValueError, match="id_num"):
        live_model.properties.ph_hvac.apply_properties_from_dict(data)

    assert rm_0.properties._ph_hvac is None
    assert rm_1.properties._ph_hvac is None


# -----------------------------------------------------------------------------
# -- Nested Geometry Alignment: Faces, Apertures, Doors, Shades, Orphaned, ShadeMeshes


def test_swapped_faces_apertures_shades_and_orphaned_geometry_rejected():
    model, rm_a, _, sys_a, _ = _two_room_all_categories_model()
    front = rm_a.faces[1]
    right = rm_a.faces[2]
    front.apertures_by_ratio(0.25)
    right.apertures_by_ratio(0.25)
    front.add_outdoor_shade(Shade("Out_Shd", _rect(2.5)))
    front.add_indoor_shade(Shade("In_Shd", _rect(2.8)))

    orph_face_1 = Face("Orph_Face_1", _rect(5.0))
    orph_face_2 = Face("Orph_Face_2", _rect(6.0))
    orph_ap = Aperture("Orph_Ap", _rect(7.0))
    orph_dr = Door("Orph_Dr", _vertical_rect(0.0, 10.0, 0.0))
    orph_shd = Shade("Orph_Shd", _rect(9.0))
    mesh = ShadeMesh("Context_Mesh", Mesh3D([Point3D(0, 0, 10), Point3D(1, 0, 10), Point3D(1, 1, 10)], [(0, 1, 2)]))
    full_model = Model(
        "Full_Hvac_Model",
        list(model.rooms),
        orphaned_faces=[orph_face_1, orph_face_2],
        orphaned_apertures=[orph_ap],
        orphaned_doors=[orph_dr],
        orphaned_shades=[orph_shd],
        shade_meshes=[mesh],
    )

    aligned = full_model.to_dict()
    full_model.properties.ph_hvac.apply_properties_from_dict(aligned)
    assert rm_a.properties.ph_hvac.ventilation_system.identifier == sys_a["ventilation_systems"].identifier

    # -- Swapped walls rejected before mutating Room A
    swapped_walls = copy.deepcopy(aligned)
    swapped_walls["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 88
    swapped_walls["rooms"][0]["faces"][1], swapped_walls["rooms"][0]["faces"][2] = (
        swapped_walls["rooms"][0]["faces"][2],
        swapped_walls["rooms"][0]["faces"][1],
    )
    with pytest.raises(ValueError, match=front.identifier):
        full_model.properties.ph_hvac.apply_properties_from_dict(swapped_walls)
    assert rm_a.properties.ph_hvac.id_num == 1

    # -- Swapped outdoor/indoor shades rejected
    swapped_shades = copy.deepcopy(aligned)
    f_dict = swapped_shades["rooms"][0]["faces"][1]
    f_dict["outdoor_shades"], f_dict["indoor_shades"] = f_dict["indoor_shades"], f_dict["outdoor_shades"]
    with pytest.raises(ValueError, match="Out_Shd"):
        full_model.properties.ph_hvac.apply_properties_from_dict(swapped_shades)

    # -- Swapped orphaned faces rejected
    swapped_orph = copy.deepcopy(aligned)
    swapped_orph["orphaned_faces"][0], swapped_orph["orphaned_faces"][1] = (
        swapped_orph["orphaned_faces"][1],
        swapped_orph["orphaned_faces"][0],
    )
    with pytest.raises(ValueError, match="Orph_Face_1"):
        full_model.properties.ph_hvac.apply_properties_from_dict(swapped_orph)

    # -- Moving Room Face into orphaned_faces rejected
    moved_face = copy.deepcopy(aligned)
    popped = moved_face["rooms"][0]["faces"].pop()
    moved_face["orphaned_faces"].insert(0, popped)
    with pytest.raises(ValueError, match=popped["identifier"]):
        full_model.properties.ph_hvac.apply_properties_from_dict(moved_face)


# -----------------------------------------------------------------------------
# -- Missing, Duplicate, Wrong-Type, and Count-Mismatched Identifiers


@pytest.mark.parametrize("bad_id", ["<DELETE>", None, "", "   ", 123])
@pytest.mark.parametrize("target", ["room", "face", "aperture", "door", "shade"])
def test_missing_or_non_text_identifier_rejected_before_mutation(target, bad_id):
    model, room = _box_model()
    wall = room.faces[1]
    wall.apertures_by_ratio(0.2)
    wall.add_door(Door("Wall_Door", _vertical_rect(3.0, 0.0, 0.0)))
    wall.add_outdoor_shade(Shade("Wall_Shade", _rect(2.5)))
    room.properties.ph_hvac.id_num = 42

    data = model.to_dict()
    data["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 99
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
        model.properties.ph_hvac.apply_properties_from_dict(data)

    assert room.properties.ph_hvac.id_num == 42

    # -- Fresh Model.from_dict on a ph_hvac-only payload also rejects missing/invalid identifiers
    hvac_only = model.to_dict(included_prop=["ph_hvac"])
    face_hvac = hvac_only["rooms"][0]["faces"][1]
    fresh_record_map = {
        "room": hvac_only["rooms"][0],
        "face": face_hvac,
        "aperture": face_hvac["apertures"][0],
        "door": face_hvac["doors"][0],
        "shade": face_hvac["outdoor_shades"][0],
    }
    fresh_rec = fresh_record_map[target]
    if bad_id == "<DELETE>":
        del fresh_rec["identifier"]
    else:
        fresh_rec["identifier"] = bad_id
    with pytest.raises((KeyError, TypeError, ValueError)):
        Model.from_dict(hvac_only)


def test_duplicate_room_identifiers_load_fresh_but_rejected_in_place():
    """Fresh Model.from_dict preserves legacy duplicate-ID files; direct in-place apply rejects them."""
    rm_1 = Room.from_box("Dup_Room", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_2 = Room.from_box("Dup_Room", 4, 4, 3, origin=Point3D(10, 0, 0))
    vent_1 = _make_system(SHARED_SYSTEM_CATEGORIES[0], "1")
    vent_2 = _make_system(SHARED_SYSTEM_CATEGORIES[0], "2")
    rm_1.properties.ph_hvac.set_ventilation_system(vent_1)
    rm_2.properties.ph_hvac.set_ventilation_system(vent_2)
    model = Model("Dup_Rooms_Hvac", [rm_1, rm_2])

    data = model.to_dict()
    fresh = Model.from_dict(data)
    assert [r.properties.ph_hvac.ventilation_system.identifier for r in fresh.rooms] == [
        vent_1.identifier,
        vent_2.identifier,
    ]

    # -- Direct in-place apply rejects duplicate Room IDs (including swapped) without mutating host
    swapped = copy.deepcopy(data)
    swapped["rooms"][0], swapped["rooms"][1] = swapped["rooms"][1], swapped["rooms"][0]
    with pytest.raises(ValueError, match=r"duplicate.*Dup_Room.*Model\.from_dict"):
        model.properties.ph_hvac.apply_properties_from_dict(swapped)

    assert rm_1.properties.ph_hvac.ventilation_system.identifier == vent_1.identifier
    assert rm_2.properties.ph_hvac.ventilation_system.identifier == vent_2.identifier


def test_duplicate_face_ids_across_rooms_load_fresh_on_ph_hvac_only_dict_but_rejected_in_place():
    rm_a = Room.from_box("A", 4, 4, 3)
    rm_b = Room.from_dict(rm_a.to_dict())
    rm_b.identifier = "B"
    vent_a = _make_system(SHARED_SYSTEM_CATEGORIES[0], "A")
    vent_b = _make_system(SHARED_SYSTEM_CATEGORIES[0], "B")
    rm_a.properties.ph_hvac.set_ventilation_system(vent_a)
    rm_b.properties.ph_hvac.set_ventilation_system(vent_b)
    model = Model("Two_Renamed_Rooms", [rm_a, rm_b])

    # -- ph_hvac-only dict (no 'ph' key) still allows fresh load via Model.from_dict
    data = model.to_dict(included_prop=["ph_hvac"])
    assert "ph" not in data["properties"]
    restored = Model.from_dict(data)
    assert restored.rooms[0].properties.ph_hvac.ventilation_system.identifier == vent_a.identifier
    assert restored.rooms[1].properties.ph_hvac.ventilation_system.identifier == vent_b.identifier

    # -- Direct in-place apply rejects duplicate Face identifiers
    with pytest.raises(ValueError, match=r"duplicate.*Model\.from_dict"):
        model.properties.ph_hvac.apply_properties_from_dict(data)


def test_fresh_load_exemption_does_not_leak_to_separate_live_model_for_ph_hvac(monkeypatch):
    from honeybee.properties import ModelProperties

    rm_1 = Room.from_box("Dup_Room", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_2 = Room.from_box("Dup_Room", 4, 4, 3, origin=Point3D(10, 0, 0))
    vent_1 = _make_system(SHARED_SYSTEM_CATEGORIES[0], "1")
    vent_2 = _make_system(SHARED_SYSTEM_CATEGORIES[0], "2")
    rm_1.properties.ph_hvac.set_ventilation_system(vent_1)
    rm_2.properties.ph_hvac.set_ventilation_system(vent_2)
    live_model = Model("Live_Dup_Hvac", [rm_1, rm_2])

    swapped = live_model.to_dict()
    swapped["rooms"][0], swapped["rooms"][1] = swapped["rooms"][1], swapped["rooms"][0]
    swapped["properties"]["aa_probe"] = {"type": "Probe"}

    class _SiblingProbe(object):
        def apply_properties_from_dict(self, incoming):
            with pytest.raises(ValueError, match=r"duplicate.*Dup_Room"):
                live_model.properties.ph_hvac.apply_properties_from_dict(incoming)

    monkeypatch.setattr(ModelProperties, "aa_probe", property(lambda self: _SiblingProbe()), raising=False)

    fresh = Model.from_dict(swapped)
    assert [r.properties.ph_hvac.ventilation_system.identifier for r in fresh.rooms] == [
        vent_2.identifier,
        vent_1.identifier,
    ]
    assert [r.properties.ph_hvac.ventilation_system.identifier for r in live_model.rooms] == [
        vent_1.identifier,
        vent_2.identifier,
    ]


def test_wrong_record_type_and_count_mismatch_rejected_before_mutation():
    orph_face = Face("Shared_ID", _rect(5.0))
    rm = Room.from_box("Room_0", 4, 4, 3)
    rm.properties.ph_hvac.id_num = 7
    model = Model("Type_Check_Hvac", [rm], orphaned_faces=[orph_face])

    # -- Wrong record type with matching identifier
    shade = Shade("Shared_ID", _rect(5.0))
    data = model.to_dict()
    data["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 99
    data["orphaned_faces"][0] = shade.to_dict(abridged=True)
    with pytest.raises(ValueError, match=r"Face.*Shade.*Model\.from_dict"):
        model.properties.ph_hvac.apply_properties_from_dict(data)
    assert rm.properties.ph_hvac.id_num == 7

    # -- Fewer rooms in dict
    fewer = model.to_dict()
    fewer["rooms"] = []
    with pytest.raises(ValueError, match="Room_0"):
        model.properties.ph_hvac.apply_properties_from_dict(fewer)

    # -- Extra room in dict
    extra = model.to_dict()
    extra_room = copy.deepcopy(extra["rooms"][0])
    extra_room["identifier"] = "Extra_Room"
    extra["rooms"].append(extra_room)
    with pytest.raises(ValueError, match="Extra_Room"):
        model.properties.ph_hvac.apply_properties_from_dict(extra)


def test_invalid_top_level_and_container_inputs_raise_value_error():
    model, _ = _box_model()
    with pytest.raises(ValueError, match="host Model"):
        ModelPhHvacProperties(None).apply_properties_from_dict(model.to_dict())

    with pytest.raises(ValueError, match="Model dictionary"):
        model.properties.ph_hvac.apply_properties_from_dict({"type": "Room"})

    no_hvac = model.to_dict()
    del no_hvac["properties"]["ph_hvac"]
    with pytest.raises(ValueError, match="ModelPhHvacProperties"):
        model.properties.ph_hvac.apply_properties_from_dict(no_hvac)

    # -- Explicit wrong Model ph_hvac type tag rejected before mutating live Rooms
    bad_model_type = model.to_dict()
    bad_model_type["properties"]["ph_hvac"]["type"] = "RoomPhHvacProperties"
    bad_model_type["rooms"][0]["properties"]["ph_hvac"]["id_num"] = 99
    with pytest.raises(ValueError, match="RoomPhHvacProperties"):
        model.properties.ph_hvac.apply_properties_from_dict(bad_model_type)
    assert model.rooms[0].properties.ph_hvac.id_num == 0

    # -- ph_hvac-only dict with rooms=None loads cleanly
    empty_model = Model("Empty_Model")
    empty_data = empty_model.to_dict(included_prop=["ph_hvac"])
    empty_data["rooms"] = None
    empty_model.properties.ph_hvac.apply_properties_from_dict(empty_data)

    # -- Non-dict room element raises alignment ValueError
    bad_room = model.to_dict(included_prop=["ph_hvac"])
    bad_room["rooms"] = ["not-a-dict"]
    with pytest.raises(ValueError, match=r"Room dictionary.*Model\.from_dict"):
        model.properties.ph_hvac.apply_properties_from_dict(bad_room)

    # -- Non-dict ph_hvac block raises ValueError
    bad_ext = model.to_dict()
    bad_ext["rooms"][0]["properties"]["ph_hvac"] = "corrupt"
    with pytest.raises(ValueError, match=r"properties\.ph_hvac"):
        model.properties.ph_hvac.apply_properties_from_dict(bad_ext)


# -----------------------------------------------------------------------------
# -- Direct RoomPhHvacProperties and Sub-Object Atomicity


def test_direct_room_apply_properties_from_dict_is_atomic():
    rm = Room.from_box("Direct_Room", 4, 4, 3)
    hvac = rm.properties.ph_hvac
    orig_vent = _make_system(SHARED_SYSTEM_CATEGORIES[0], "orig")
    orig_hw = _make_system(SHARED_SYSTEM_CATEGORIES[1], "orig")
    orig_pv = _make_system(SHARED_SYSTEM_CATEGORIES[2], "orig")
    new_vent = _make_system(SHARED_SYSTEM_CATEGORIES[0], "new")
    new_pv = _make_system(SHARED_SYSTEM_CATEGORIES[2], "new")
    hvac.id_num = 5
    hvac.set_ventilation_system(orig_vent)
    hvac.set_hot_water_system(orig_hw)
    hvac.add_renewable_device(orig_pv)

    # -- Fails on hot_water_system_id AFTER valid id_num, ventilation_system_id, and renewable_device_ids
    with pytest.raises(ValueError, match="missing_hw"):
        hvac.apply_properties_from_dict(
            {
                "id_num": 99,
                "ventilation_system_id": new_vent.identifier,
                "hot_water_system_id": "missing_hw",
                "renewable_device_ids": [new_pv.identifier],
            },
            {
                "ventilation_systems": {new_vent.identifier: new_vent},
                "hot_water_systems": {},
                "renewable_devices": {new_pv.identifier: new_pv},
            },
        )

    # -- Nothing changed on live RoomPhHvacProperties
    assert hvac.id_num == 5
    assert hvac.ventilation_system is orig_vent
    assert hvac.hot_water_system is orig_hw
    assert [d.identifier for d in hvac.renewable_devices] == [orig_pv.identifier]

    # -- Standalone RoomPhHvacProperties.from_dict applies the same integer id_num contract
    for bad_id in ("bad", True, 7.0, None):
        with pytest.raises(ValueError, match="id_num"):
            RoomPhHvacProperties.from_dict({"type": "RoomPhHvacProperties", "id_num": bad_id}, None)

    # -- Bad id_num, bad type, conflicting link+inline, non-text/unhashable IDs rejected without mutation
    for bad_payload in (
        {"id_num": "bad"},
        {"id_num": True},
        {"type": "WrongType", "id_num": 1},
        {"id_num": 1, "ventilation_system_id": None, "ventilation_system": {}},
        {"id_num": 1, "hot_water_system_id": None, "hot_water_system": {}},
        {"id_num": 1, "ventilation_system_id": ["unhashable"]},
        {"id_num": 1, "hot_water_system_id": 123},
        {"id_num": 1, "ventilation_system": "not-a-dict"},
        {"id_num": 1, "renewable_device_ids": [["unhashable"]]},
    ):
        with pytest.raises(ValueError):
            hvac.apply_properties_from_dict(bad_payload, {})
        assert hvac.id_num == 5
        assert hvac.ventilation_system is orig_vent
        assert hvac.hot_water_system is orig_hw


@pytest.mark.parametrize(
    "cls, valid_types",
    [
        (FacePhHvacProperties, ("FacePhHvacProperties", "FacePhHvacPropertiesAbridged")),
        (AperturePhHvacProperties, ("AperturePhHvacProperties", "AperturePhHvacPropertiesAbridged")),
        (DoorPhHvacProperties, ("DoorPhHvacProperties", "DoorPhHvacPropertiesAbridged")),
        (ShadePhHvacProperties, ("ShadePhHvacProperties", "ShadePhHvacPropertiesAbridged")),
    ],
)
def test_sub_object_ph_hvac_apply_validates_type_and_accepts_none(cls, valid_types):
    prop = cls(None)
    prop.apply_properties_from_dict(None)
    prop.apply_properties_from_dict({})
    for t in valid_types:
        prop.apply_properties_from_dict({"type": t})

    with pytest.raises(ValueError):
        prop.apply_properties_from_dict("not-a-dict")
    with pytest.raises(ValueError, match="WrongType"):
        prop.apply_properties_from_dict({"type": "WrongType"})


# -----------------------------------------------------------------------------
# -- Preserved Behavior: Aligned In-Place Apply, Shared Identity, Omitted Room, v1 & v2


@pytest.mark.parametrize("version", ["v2", "v1"])
def test_aligned_in_place_apply_updates_shared_systems_and_preserves_identity(version):
    rm_a = Room.from_box("Room_A", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_b = Room.from_box("Room_B", 4, 4, 3, origin=Point3D(10, 0, 0))
    rm_c = Room.from_box("Room_C", 4, 4, 3, origin=Point3D(20, 0, 0))
    shared = {}
    for category in SHARED_SYSTEM_CATEGORIES:
        sys = _make_system(category, "shared")
        shared[category.registry_key] = sys
        _serve(rm_a, category, sys)
        _serve(rm_b, category, sys)
    model = Model("Shared_Hvac", [rm_a, rm_b, rm_c])
    source_data = model.to_dict()
    if version == "v1":
        source_data = as_v1(copy.deepcopy(source_data))

    # -- Mutate the live model in place before re-applying source_data
    rm_a_ref = rm_a.properties.ph_hvac
    rm_a_ref.clear_systems()
    rm_a_ref.id_num = 123
    rm_c.properties.ph_hvac.set_ventilation_system(_make_system(SHARED_SYSTEM_CATEGORIES[0], "stale"))

    model.properties.ph_hvac.apply_properties_from_dict(source_data)

    assert rm_a_ref.id_num == 0
    for category in SHARED_SYSTEM_CATEGORIES:
        a_objs = _held_objects(rm_a, category)
        b_objs = _held_objects(rm_b, category)
        c_objs = _held_objects(rm_c, category)
        assert len(a_objs) == 1 and a_objs[0] is b_objs[0] and c_objs == [], category.kind
        assert a_objs[0].is_read_only
        assert a_objs[0].identifier == shared[category.registry_key].identifier


def test_aligned_in_place_apply_clears_room_omitting_ph_hvac():
    model, rm_a, rm_b, _, sys_b = _two_room_all_categories_model()
    data = model.to_dict()
    del data["rooms"][0]["properties"]["ph_hvac"]
    # -- Remove Room A's now-unused systems from v2 registries so v2 validation passes
    for category in SHARED_SYSTEM_CATEGORIES:
        data["properties"]["ph_hvac"][category.registry_key] = [
            d
            for d in data["properties"]["ph_hvac"][category.registry_key]
            if d["identifier"] == sys_b[category.registry_key].identifier
        ]

    model.properties.ph_hvac.apply_properties_from_dict(data)

    assert rm_a.properties.ph_hvac.id_num == 0
    for category in SHARED_SYSTEM_CATEGORIES:
        assert _held_ids(rm_a, category) == [], category.kind
        assert _held_ids(rm_b, category) == [sys_b[category.registry_key].identifier], category.kind


def test_omitted_room_ph_hvac_not_cleared_on_preflight_failure_and_not_allocated_when_absent():
    model, rm_a, rm_b, sys_a, sys_b = _two_room_all_categories_model()
    data = model.to_dict()
    del data["rooms"][0]["properties"]["ph_hvac"]
    for category in SHARED_SYSTEM_CATEGORIES:
        data["properties"]["ph_hvac"][category.registry_key] = [
            d
            for d in data["properties"]["ph_hvac"][category.registry_key]
            if d["identifier"] == sys_b[category.registry_key].identifier
        ]
    data["rooms"][1]["properties"]["ph_hvac"]["id_num"] = "bad"

    with pytest.raises(ValueError, match="id_num"):
        model.properties.ph_hvac.apply_properties_from_dict(data)

    # -- Room A still keeps all original systems because Room B failed preflight
    assert rm_a.properties.ph_hvac.id_num == 1
    for category in SHARED_SYSTEM_CATEGORIES:
        assert _held_ids(rm_a, category) == [sys_a[category.registry_key].identifier], category.kind

    # -- Untouched live Room stays unallocated when incoming dict omits its ph_hvac
    rm_clean = Room.from_box("Clean_Room", 4, 4, 3)
    clean_model = Model("Clean_Model", [rm_clean])
    assert rm_clean.properties._ph_hvac is None
    clean_data = Model("Clean_Model", [Room.from_box("Clean_Room", 4, 4, 3)]).to_dict()
    del clean_data["rooms"][0]["properties"]["ph_hvac"]
    clean_model.properties.ph_hvac.apply_properties_from_dict(clean_data)
    assert rm_clean.properties._ph_hvac is None


def test_v1_merged_hot_water_copies_apply_in_place_as_one_shared_system():
    """v1 files with two identical hot water copies sharing pipes under different room IDs merge in place."""
    from honeybee_phhvac.hot_water_piping import PhHvacPipeTrunk

    rm_a = Room.from_box("Room_A", 4, 4, 3, origin=Point3D(0, 0, 0))
    rm_b = Room.from_box("Room_B", 4, 4, 3, origin=Point3D(10, 0, 0))
    hw = PhHotWaterSystem()
    hw.identifier = "hw_shared"
    hw.display_name = "Shared HW"
    hw.add_heater(PhHvacHotWaterHeaterElectric())
    trunk = PhHvacPipeTrunk()
    trunk.identifier = "shared_trunk"
    hw.add_distribution_piping(trunk)
    hw_ro = hw.as_read_only()
    rm_a.properties.ph_hvac.set_hot_water_system(hw_ro)
    rm_b.properties.ph_hvac.set_hot_water_system(hw_ro)
    model = Model("Merged_HW_V1", [rm_a, rm_b])

    v1_data = as_v1(copy.deepcopy(model.to_dict()))
    # -- Simulate v1 defect: same hot water system configuration saved under two distinct identifiers
    v1_data["rooms"][1]["properties"]["ph_hvac"]["hot_water_system"]["identifier"] = "distinct_v1_hw_copy_id"

    rm_a.properties.ph_hvac.clear_systems()
    rm_b.properties.ph_hvac.clear_systems()
    model.properties.ph_hvac.apply_properties_from_dict(v1_data)

    assert rm_a.properties.ph_hvac.hot_water_system is not None
    assert rm_a.properties.ph_hvac.hot_water_system is rm_b.properties.ph_hvac.hot_water_system
    assert rm_a.properties.ph_hvac.hot_water_system.is_read_only
