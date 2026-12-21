# -*- coding: utf-8 -*-
"""Shared collections v2 phase 04: one read-only Ventilation System shared by the HB Rooms it serves.

https://github.com/PH-Tools/honeybee_ph/issues/211
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.line import LineSegment3D
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph.space import Space
from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.ducting import PhDuctElement, PhDuctSegment
from honeybee_phhvac.properties.room import RoomPhHvacProperties, get_ventilation_system_from_space
from honeybee_phhvac.ventilation import PhVentilationSystem, Ventilator


def _duct(duct_type, length=3.0, name="duct"):
    element = PhDuctElement(name, duct_type)
    element.add_segment(PhDuctSegment(LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(length, 0, 0))))
    return element


def _system(name="ERV", n_ducts=1):
    ventilator = Ventilator()
    ventilator.display_name = "Unit"
    ventilator.sensible_heat_recovery = 0.8
    supply = [_duct(1, name="sup{}".format(i)) for i in range(n_ducts)]
    exhaust = [_duct(2, name="exh{}".format(i)) for i in range(n_ducts)]
    return PhVentilationSystem.balanced_hrv(ventilator, supply, exhaust, display_name=name)


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _vent(room):
    return room.properties.ph_hvac.ventilation_system


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def _reload(model):
    return Model.from_dict(_json(model))


# -----------------------------------------------------------------------------
# -- Assignment and sharing


def test_assigned_system_is_shared_read_only_and_the_input_stays_editable():
    system = _system()
    before = system.to_dict()
    rooms = _rooms()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(system)

    held = _vent(rooms[0])
    assert held.is_read_only and held is not system
    # -- Each assignment snapshots the editable input: equal values, one definition in the Model.
    assert all(_vent(r).has_same_configuration(held) for r in rooms)
    assert len(Model("m", rooms).properties.ph_hvac.ventilation_systems) == 1
    assert not system.is_read_only and system.to_dict() == before

    shared = system.as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    assert all(_vent(r) is shared for r in rooms)

    system.display_name = "Edited input"  # -- Never reaches the HB Rooms
    assert held.display_name == "ERV"


@pytest.mark.parametrize(
    "edit",
    [
        lambda s: setattr(s, "display_name", "x"),
        lambda s: setattr(s.ventilation_unit, "sensible_heat_recovery", 0.5),
        lambda s: s.supply_ducting.append(_duct(1)),
        lambda s: s.add_exhaust_duct_element(_duct(2)),
        lambda s: setattr(s.supply_ducting[0].segments[0], "diameter", 0.2),
        lambda s: s.supply_ducting[0].clear_segments(),
        lambda s: s.user_data.update({"k": 1}),
    ],
)
def test_every_in_place_edit_of_a_held_system_is_refused_naming_duplicate(edit):
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(_system())

    with pytest.raises(ReadOnlyError, match="duplicate"):
        edit(_vent(room))


def test_duplicate_is_an_editable_copy_of_the_same_installation():
    rooms = _rooms("AB")
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    edited = _vent(rooms[0]).duplicate()

    assert not edited.is_read_only and edited.identifier == _vent(rooms[0]).identifier
    edited.ventilation_unit.sensible_heat_recovery = 0.9
    edited = edited.as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(edited)

    assert _vent(rooms[0]) is _vent(rooms[1])
    assert _vent(rooms[0]).ventilation_unit.sensible_heat_recovery == 0.9


def test_none_clears_and_a_non_system_or_blank_identifier_is_refused():
    room = _rooms("A")[0]
    ph_hvac = room.properties.ph_hvac
    ph_hvac.set_ventilation_system(_system())
    ph_hvac.set_ventilation_system(None)
    assert ph_hvac.ventilation_system is None

    with pytest.raises(TypeError, match="PhVentilationSystem"):
        ph_hvac.set_ventilation_system(Ventilator())
    blank = _system()
    blank.identifier = "  "
    with pytest.raises(ValueError, match="nonblank"):
        ph_hvac.set_ventilation_system(blank)
    assert ph_hvac.ventilation_system is None


def test_a_system_without_a_ventilator_or_ducts_is_kept():
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(PhVentilationSystem())

    reloaded = _reload(Model("m", [room]))

    system = _vent(reloaded.rooms[0])
    assert system.ventilation_unit is None and system.supply_ducting == [] and system.exhaust_ducting == []


def test_setting_the_ventilator_never_renames_the_callers_ventilator():
    ventilator = Ventilator()
    system = PhVentilationSystem()
    system.display_name = "ERV-1"
    system.ventilation_unit = ventilator

    assert ventilator.display_name == "_unnamed_ventilator_"
    assert system.ventilation_unit.display_name == "ERV-1"
    assert system.ventilation_unit.identifier == ventilator.identifier


# -----------------------------------------------------------------------------
# -- Copies


def test_room_and_model_duplicates_share_the_held_system():
    rooms = _rooms()
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    model = Model("m", rooms)

    copied = model.duplicate()

    assert all(_vent(r) is _vent(rooms[0]) for r in copied.rooms)
    assert _vent(rooms[0].duplicate()) is _vent(rooms[0])
    assert len(copied.properties.ph_hvac.ventilation_systems) == 1


def test_deepcopy_restores_protection_and_hb_rooms_copied_together_keep_one_system():
    rooms = _rooms()
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)

    copies = copy.deepcopy(rooms)

    held = _vent(copies[0])
    assert held.is_read_only and held is not _vent(rooms[0])
    assert all(_vent(r) is held for r in copies)
    assert held.has_same_configuration(_vent(rooms[0]))


# -----------------------------------------------------------------------------
# -- Identity and conflicts


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_two_different_systems_under_one_identifier_are_refused_in_either_order(order):
    first = _system()
    second = first.duplicate()
    second.ventilation_unit.sensible_heat_recovery = 0.6
    rooms = _rooms("AB")
    rooms[order[0]].properties.ph_hvac.set_ventilation_system(first)
    rooms[order[1]].properties.ph_hvac.set_ventilation_system(second)

    with pytest.raises(ValueError, match="HB Room 'A'.*HB Room 'B'.*differ in: ventilation_unit"):
        Model("m", rooms).properties.ph_hvac.ventilation_systems


def test_copies_that_differ_only_in_the_exporter_id_num_are_one_system():
    first = _system()
    second = first.duplicate()
    second.id_num = 1
    rooms = _rooms("AB")
    rooms[0].properties.ph_hvac.set_ventilation_system(first)
    rooms[1].properties.ph_hvac.set_ventilation_system(second)
    model = Model("m", rooms)

    assert [s.identifier for s in model.properties.ph_hvac.ventilation_systems] == [first.identifier]
    reloaded = _reload(model)
    assert _vent(reloaded.rooms[0]) is _vent(reloaded.rooms[1])


def test_two_equal_systems_with_their_own_identifiers_stay_two():
    rooms = _rooms("AB")
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(_system())

    assert len(Model("m", rooms).properties.ph_hvac.ventilation_systems) == 2


# -----------------------------------------------------------------------------
# -- v2 HBJSON


def _six_room_model():
    """One system on three HB Rooms (one without PH Spaces), a second on two, one HB Room unassigned."""
    rooms = _rooms("ABCDEF")
    for room in rooms[:2] + rooms[3:5] + rooms[5:]:
        room.properties.ph.add_new_space(Space(room))
    first, second = _system("ERV-1", n_ducts=0), _system("ERV-2", n_ducts=2)
    for room in rooms[:3]:
        room.properties.ph_hvac.set_ventilation_system(first)
    for room in rooms[3:5]:
        room.properties.ph_hvac.set_ventilation_system(second)
    return Model("six", rooms), first, second


def test_v2_writes_each_system_once_and_links_every_hb_room():
    model, first, second = _six_room_model()

    data = _json(model)

    hvac = data["properties"]["ph_hvac"]
    assert hvac["registry_version"] == 2
    assert [d["identifier"] for d in hvac["ventilation_systems"]] == [first.identifier, second.identifier]
    links = [r["properties"]["ph_hvac"]["ventilation_system_id"] for r in data["rooms"]]
    assert links == [first.identifier] * 3 + [second.identifier] * 2 + [None]
    assert all("ventilation_system" not in r["properties"]["ph_hvac"] for r in data["rooms"])
    # -- The other HVAC categories are still embedded on each HB Room until their own phases.
    assert set(hvac) == {"type", "registry_version", "ventilation_systems", "hot_water_systems"}


def test_v2_reload_twice_gives_one_shared_object_per_system_and_the_same_file():
    model, first, second = _six_room_model()

    once = _reload(model)
    twice = _reload(once)

    rooms = twice.rooms
    assert all(_vent(r) is _vent(rooms[0]) for r in rooms[:3])
    assert all(_vent(r) is _vent(rooms[3]) for r in rooms[3:5])
    assert _vent(rooms[5]) is None
    assert _vent(rooms[0]).supply_ducting == [] and len(_vent(rooms[3]).exhaust_ducting) == 2
    assert not rooms[2].properties.ph.spaces and _vent(rooms[2]) is not None
    assert _json(twice)["properties"]["ph_hvac"] == _json(model)["properties"]["ph_hvac"]
    assert _vent(rooms[3]).durable_dict() == second.as_read_only().durable_dict()


def test_standalone_hb_room_embeds_its_system():
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(_system())

    restored = Room.from_dict(json.loads(json.dumps(room.to_dict())))

    assert _vent(restored).has_same_configuration(_vent(room))
    assert _vent(restored).is_read_only


def _v2_data():
    model, first, _ = _six_room_model()
    return _json(model), first


@pytest.mark.parametrize(
    "corrupt, message",
    [
        (
            lambda d, s: d["rooms"][0]["properties"]["ph_hvac"].pop("ventilation_system_id"),
            "no 'ventilation_system_id'",
        ),
        (lambda d, s: d["rooms"][0]["properties"]["ph_hvac"].update(ventilation_system_id="lost"), "does not define"),
        (lambda d, s: d["rooms"][0]["properties"]["ph_hvac"].update(ventilation_system_id=7), "identifier or null"),
        (
            lambda d, s: d["rooms"][0]["properties"]["ph_hvac"].update(ventilation_system=s.to_dict()),
            "must link to its Ventilation System",
        ),
        (
            lambda d, s: d["properties"]["ph_hvac"]["ventilation_systems"].append(
                d["properties"]["ph_hvac"]["ventilation_systems"][0]
            ),
            "twice",
        ),
        (
            lambda d, s: d["properties"]["ph_hvac"]["ventilation_systems"].append(_system().to_dict()),
            "No HB Room uses",
        ),
        (lambda d, s: d["properties"]["ph_hvac"]["ventilation_systems"][0].update(identifier=5), "not text"),
        (lambda d, s: d["properties"]["ph_hvac"].update(ventilation_systems={}), "must be a list"),
        (lambda d, s: d["properties"]["ph_hvac"].update(registry_version=3), "registry version 3"),
    ],
)
def test_strict_v2_reader_refuses_broken_links_and_definitions(corrupt, message):
    data, first = _v2_data()
    corrupt(data, first)

    with pytest.raises(Exception, match=message):
        Model.from_dict(data)


# -----------------------------------------------------------------------------
# -- v1 HBJSON


def _as_v1(data):
    """Rewrite a v2 dict the way v1 wrote it: a full system on every HB Room, nothing at the Model."""
    hvac = data["properties"]["ph_hvac"]
    hvac.pop("registry_version")
    for category in ("ventilation_system", "hot_water_system"):
        definitions = dict((d["identifier"], d) for d in hvac.pop(category + "s"))
        for rm in data["rooms"]:
            rm_hvac = rm["properties"]["ph_hvac"]
            key = rm_hvac.pop(category + "_id")
            rm_hvac[category] = copy.deepcopy(definitions[key]) if key else None
    return data


def test_v1_embedded_copies_load_as_one_shared_system_each():
    data, first = _v2_data()

    rooms = Model.from_dict(_as_v1(data)).rooms

    assert all(_vent(r) is _vent(rooms[0]) for r in rooms[:3])
    assert _vent(rooms[0]).identifier == first.identifier and _vent(rooms[5]) is None


def test_v1_copies_with_different_exporter_id_nums_load_as_one_system():
    # -- v1 PHX wrote the PHX device number back onto one source copy: "0 and 1".
    data = _as_v1(_v2_data()[0])
    data["rooms"][1]["properties"]["ph_hvac"]["ventilation_system"]["id_num"] = 1

    rooms = Model.from_dict(data).rooms

    assert _vent(rooms[0]) is _vent(rooms[1])


def test_v1_copies_missing_later_added_fields_agree_after_loading():
    data = _as_v1(_v2_data()[0])
    data["rooms"][1]["properties"]["ph_hvac"]["ventilation_system"]["ventilation_unit"].pop(
        "subsoil_heat_exchange_efficiency", None
    )
    data["rooms"][1]["properties"]["ph_hvac"]["ventilation_system"].pop("user_data")

    rooms = Model.from_dict(data).rooms

    assert _vent(rooms[0]) is _vent(rooms[1])


def test_v1_different_copies_under_one_identifier_are_refused():
    data = _as_v1(_v2_data()[0])
    data["rooms"][1]["properties"]["ph_hvac"]["ventilation_system"]["display_name"] = "Other"

    with pytest.raises(Exception, match="Two different Ventilation Systems.*display_name"):
        Model.from_dict(data)


def test_v1_file_with_v2_links_or_model_list_is_refused():
    data = _as_v1(_v2_data()[0])
    data["rooms"][0]["properties"]["ph_hvac"]["ventilation_system_id"] = "x"
    with pytest.raises(Exception, match="no 'registry_version'"):
        Model.from_dict(data)

    data = _as_v1(_v2_data()[0])
    data["properties"]["ph_hvac"]["ventilation_systems"] = []
    with pytest.raises(Exception, match="no 'registry_version'"):
        Model.from_dict(data)


def test_v1_hb_room_without_a_ventilation_key_has_no_system():
    data = _as_v1(_v2_data()[0])
    data["rooms"][0]["properties"]["ph_hvac"].pop("ventilation_system")

    assert _vent(Model.from_dict(data).rooms[0]) is None


# -----------------------------------------------------------------------------
# -- Transforms, units and prefix


def _segment_points(system):
    return [(seg.geometry.p, seg.geometry.p2) for duct in system.supply_ducting for seg in duct.segments]


def test_a_whole_model_move_moves_each_duct_once_and_keeps_one_definition():
    model, first, _ = _six_room_model()
    shared = _system("ERV-3")
    for room in model.rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)

    model.move(Vector3D(0, 2, 0))

    systems = model.properties.ph_hvac.ventilation_systems
    assert len(systems) == 1 and systems[0].is_read_only
    assert _segment_points(systems[0]) == [(Point3D(0, 2, 0), Point3D(3, 2, 0))]
    assert systems[0].identifier == shared.identifier
    assert _segment_points(_vent(_reload(model).rooms[0])) == [(Point3D(0, 2, 0), Point3D(3, 2, 0))]


@pytest.mark.parametrize(
    "transform, expected",
    [
        (lambda m: m.rotate_xy(90, Point3D()), (Point3D(0, 0, 0), Point3D(0, 3, 0))),
        (lambda m: m.rotate(Vector3D(0, 0, 1), 90, Point3D()), (Point3D(0, 0, 0), Point3D(0, 3, 0))),
        (lambda m: m.reflect(Plane(Vector3D(1, 0, 0), Point3D(0, 0, 0))), (Point3D(0, 0, 0), Point3D(-3, 0, 0))),
        (lambda m: m.scale(2), (Point3D(0, 0, 0), Point3D(6, 0, 0))),
    ],
)
def test_every_model_transform_applies_once(transform, expected):
    rooms = _rooms()
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    model = Model("m", rooms)

    transform(model)

    (system,) = model.properties.ph_hvac.ventilation_systems
    (points,) = _segment_points(system)
    assert all(a.is_equivalent(b, 1e-9) for a, b in zip(points, expected))


def test_units_conversion_scales_ducts_once_and_back():
    rooms = _rooms()
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    model = Model("m", rooms, units="Meters")

    model.convert_to_units("Feet")
    (system,) = model.properties.ph_hvac.ventilation_systems
    segment = system.supply_ducting[0].segments[0]
    assert segment.length == pytest.approx(3 / 0.3048)
    assert segment.diameter == pytest.approx(0.16 / 0.3048)

    model.convert_to_units("Meters")
    (system,) = model.properties.ph_hvac.ventilation_systems
    assert system.supply_ducting[0].length == pytest.approx(3.0)


def test_a_prefixed_copy_is_a_new_installation_shared_by_the_hb_rooms_copied_together():
    rooms = _rooms("AB")
    shared = _system().as_read_only()
    for room in rooms:
        room.properties.ph_hvac.set_ventilation_system(shared)
    source = _vent(rooms[0])

    copies = [room.duplicate() for room in rooms]
    for room in copies:
        room.add_prefix("Bldg2")
        room.move(Vector3D(0, 20, 0))
    model = Model("m", rooms + copies)

    copied = _vent(copies[0])
    # -- Each HB Room derives the same new installation: one definition in the Model.
    assert _vent(copies[1]).has_same_configuration(copied) and copied.is_read_only
    assert copied.identifier != source.identifier
    assert copied.ventilation_unit.identifier != source.ventilation_unit.identifier
    duct_ids = lambda s: [d.identifier for d in s.supply_ducting + s.exhaust_ducting]
    seg_ids = lambda s: [g.identifier for d in s.supply_ducting + s.exhaust_ducting for g in d.segments]
    assert not set(duct_ids(copied)) & set(duct_ids(source))
    assert not set(seg_ids(copied)) & set(seg_ids(source))
    assert len(model.properties.ph_hvac.ventilation_systems) == 2
    assert source.prefixed("Bldg2").durable_dict() == _vent(rooms[0].duplicate()).prefixed("Bldg2").durable_dict()


def test_a_blank_prefix_keeps_the_installation():
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(_system())
    held = _vent(room)

    room.properties.ph_hvac.add_prefix("  ")

    assert _vent(room) is held
    with pytest.raises(TypeError, match="text prefix"):
        held.prefixed(None)


def test_a_copy_moved_without_a_prefix_conflicts_when_recombined():
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(_system())
    moved = room.duplicate()
    moved.identifier = "A2"
    moved.display_name = "A2"
    moved.move(Vector3D(0, 20, 0))

    with pytest.raises(ValueError, match="differ in: exhaust_ducting, supply_ducting"):
        Model("m", [room, moved]).properties.ph_hvac.ventilation_systems


# -----------------------------------------------------------------------------
# -- Review round 1


def _space_service(model):
    """Each PH Space's Ventilation System identifier, through its host HB Room."""
    systems = [get_ventilation_system_from_space(sp) for rm in model.rooms for sp in rm.properties.ph.spaces]
    return [s.identifier if s else None for s in systems]


def test_ph_spaces_reach_their_service_through_the_host_live_and_after_reload():
    model, first, second = _six_room_model()
    expected = [first.identifier] * 2 + [second.identifier] * 2 + [None]

    assert _space_service(model) == expected
    assert _space_service(_reload(model)) == expected


@pytest.mark.parametrize("raw", [1, None, ""])
def test_a_non_text_or_blank_raw_identifier_is_refused(raw):
    system = _system()
    system.identifier = raw

    with pytest.raises(ValueError, match="nonblank text identifier"):
        _rooms("A")[0].properties.ph_hvac.set_ventilation_system(system)


@pytest.mark.parametrize("payload", [{}, [], 0])
def test_a_malformed_v2_hb_room_payload_is_refused_not_read_as_absent(payload):
    data, _ = _v2_data()
    data["rooms"][1]["properties"]["ph_hvac"] = payload

    with pytest.raises(Exception, match="ventilation_system_id|must be a dict"):
        Model.from_dict(data)


def test_two_systems_may_each_own_a_copy_of_one_source_duct():
    # -- Ducts are owned by their system: one duct component reused on two systems gives
    # -- each installation that duct.
    first = _system("ERV-1")
    second = _system("ERV-2")
    second.supply_ducting = [first.supply_ducting[0].duplicate()]
    rooms = _rooms("AB")
    rooms[0].properties.ph_hvac.set_ventilation_system(first)
    rooms[1].properties.ph_hvac.set_ventilation_system(second)
    model = Model("m", rooms)

    assert len(model.properties.ph_hvac.ventilation_systems) == 2
    loaded = _reload(model)
    assert [len(_vent(r).supply_ducting) for r in loaded.rooms] == [1, 1]


def test_a_duct_element_listing_one_segment_twice_is_refused():
    d = _duct(1).to_dict()
    (seg,) = d["segments"].values()
    d["segments"]["other-key"] = dict(seg, diameter=0.3)

    with pytest.raises(ValueError, match="twice"):
        PhDuctElement.from_dict(d)


def test_duct_segment_identifiers_1_and_text_1_are_one_segment_refused():
    d = _duct(1).to_dict()
    (seg,) = d["segments"].values()
    d["segments"] = {"a": dict(seg, identifier=1), "b": dict(seg, identifier="1")}

    with pytest.raises(ValueError, match="twice"):
        PhDuctElement.from_dict(d)


@pytest.mark.parametrize("drop", ["ph_hvac", "ph"])
def test_a_null_model_extension_with_room_links_is_refused(drop):
    data, _ = _v2_data()
    data["properties"][drop] = None

    with pytest.raises(Exception, match="no '{}' properties".format(drop)):
        Model.from_dict(data)


def test_v2_definition_listing_one_duct_twice_is_refused_on_load():
    data, _ = _v2_data()
    definition = data["properties"]["ph_hvac"]["ventilation_systems"][1]
    definition["exhaust_ducting"][0]["identifier"] = definition["supply_ducting"][0]["identifier"]

    with pytest.raises(Exception, match="different Duct Elements"):
        Model.from_dict(data)


@pytest.mark.parametrize("drop, link", [("ph_hvac", "ventilation_system_id"), ("ph", "ph_bldg_segment_id")])
def test_room_links_without_their_model_extension_are_refused(drop, link):
    data, _ = _v2_data()
    del data["properties"][drop]

    with pytest.raises(Exception, match="'{}'.*no '{}' properties".format(link, drop)):
        Model.from_dict(data)


def test_direct_room_apply_refuses_an_unresolved_reference():
    properties = RoomPhHvacProperties(_host=None)
    payload = {"id_num": 0, "ventilation_system_id": "lost"}

    with pytest.raises(ValueError, match="'lost', which is not given"):
        properties.apply_properties_from_dict(payload, {"ventilation_systems": {}})


def test_a_system_listing_two_different_ducts_under_one_identifier_is_refused():
    system = _system()
    system.exhaust_ducting[0].identifier = system.supply_ducting[0].identifier
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(system)

    with pytest.raises(ValueError, match="different Duct Elements under the identifiers"):
        Model("m", [room]).properties.ph_hvac.ventilation_systems


def test_a_system_listing_one_duct_twice_still_loads_as_older_versions_wrote_it():
    duct = _duct(1)
    system = PhVentilationSystem.balanced_hrv(_system().ventilation_unit, [duct, duct], [])
    room = _rooms("A")[0]
    room.properties.ph_hvac.set_ventilation_system(system)

    loaded = _vent(_reload(Model("m", [room])).rooms[0])
    assert [d.identifier for d in loaded.supply_ducting] == [duct.identifier] * 2
