# -*- coding: utf-8 -*-
"""Shared collections v2 phase 05: one read-only Hot Water System shared by the HB Rooms it serves.

https://github.com/PH-Tools/honeybee_ph/issues/213
"""

import copy
import itertools
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.line import LineSegment3D
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterElectric, PhHvacHotWaterTank
from honeybee_phhvac.hot_water_piping import PhHvacPipeBranch, PhHvacPipeElement, PhHvacPipeSegment, PhHvacPipeTrunk
from honeybee_phhvac.hot_water_piping_method import PhHwPipingMethodSimplifiedCalculator
from honeybee_phhvac.hot_water_system import PhHotWaterSystem, distinct_hot_water_systems
from honeybee_phhvac.properties.room import RoomPhHvacProperties

from ._v1_hbjson import as_v1


def _pipe(length=3.0, name="pipe"):
    element = PhHvacPipeElement()
    element.display_name = name
    element.add_segment(PhHvacPipeSegment(LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(length, 0, 0))))
    return element


def _system(name="DHW", n_taps=4):
    """A four-tap system: one Trunk, one Branch, n_taps fixture pipes, a tank, a heater and recirculation."""
    branch = PhHvacPipeBranch()
    branch.pipe_element = _pipe(name="branch")
    for i in range(n_taps):
        branch.add_fixture(_pipe(name="tap{}".format(i)))
    trunk = PhHvacPipeTrunk()
    trunk.pipe_element = _pipe(name="trunk")
    trunk.add_branch(branch)

    system = PhHotWaterSystem()
    system.display_name = name
    system.tank_1 = PhHvacHotWaterTank()
    system.add_heater(PhHvacHotWaterHeaterElectric())
    system.add_distribution_piping(trunk)
    system.add_recirc_piping(_pipe(name="recirc"))
    system.piping_method = PhHwPipingMethodSimplifiedCalculator()
    return system


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _hw(room):
    return room.properties.ph_hvac.hot_water_system


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def _reload(model):
    return Model.from_dict(_json(model))


def _model(system, names="ABC"):
    """HB Rooms sharing one system, as Apply SHW System assigns it."""
    shared = system.as_read_only()
    rooms = _rooms(names)
    for room in rooms:
        room.properties.ph_hvac.set_hot_water_system(shared)
    return Model("m", rooms)


def _taps(model):
    return sum(s.number_tap_points for s in model.properties.ph_hvac.hot_water_systems)


# -----------------------------------------------------------------------------
# -- Assignment and sharing


def test_assigned_system_is_shared_read_only_and_the_input_stays_editable():
    system = _system()
    before = system.to_dict()
    model = _model(system)

    held = _hw(model.rooms[0])
    assert held.is_read_only and held is not system
    assert len(model.properties.ph_hvac.hot_water_systems) == 1
    assert not system.is_read_only and system.to_dict() == before

    shared = system.as_read_only()
    for room in model.rooms:
        room.properties.ph_hvac.set_hot_water_system(shared)
    assert all(_hw(r) is shared for r in model.rooms)

    system.display_name = "Edited input"  # -- Never reaches the HB Rooms
    assert held.display_name == "DHW"


@pytest.mark.parametrize(
    "edit",
    [
        lambda s: setattr(s, "display_name", "x"),
        lambda s: setattr(s, "number_tap_points", 2),
        lambda s: s.add_heater(PhHvacHotWaterHeaterElectric()),
        lambda s: s.clear_distribution_piping(),
        lambda s: setattr(s.tank_1, "storage_capacity", 1.0),
        lambda s: setattr(list(s.heaters)[0], "percent_coverage", 0.5),
        lambda s: list(s.distribution_piping)[0].branches[0].fixtures.append(_pipe()),
        lambda s: list(s.distribution_piping)[0].branches[0].user_data.update(note="x"),
        lambda s: setattr(s.piping_method, "num_bathrooms", 3),
    ],
)
def test_a_held_system_refuses_every_in_place_edit(edit):
    held = _hw(_model(_system(), "A").rooms[0])

    with pytest.raises(ReadOnlyError, match="duplicate"):
        edit(held)


def test_duplicate_keeps_every_identifier_and_shares_no_child():
    held = _hw(_model(_system(), "A").rooms[0])

    copy_ = held.duplicate()

    assert not copy_.is_read_only
    assert copy_.identifier == held.identifier
    assert copy_.has_same_configuration(held)
    (heater,) = copy_.heaters
    (source_heater,) = held.heaters
    assert heater.identifier == source_heater.identifier and heater is not source_heater
    # -- Revise one Branch's fixture and user data: the held system is unchanged.
    branch = list(copy_.distribution_piping)[0].branches[0]
    branch.user_data["note"] = "revised"
    branch.fixtures[0].display_name = "revised"
    heater.percent_coverage = 0.5
    copy_.tank_1.storage_capacity = 1.0
    held_branch = list(held.distribution_piping)[0].branches[0]
    assert "note" not in held_branch.user_data
    assert held_branch.fixtures[0].display_name == "tap0"
    assert source_heater.percent_coverage == 1.0
    assert held.tank_1.storage_capacity == 300


def test_room_and_model_copies_share_one_system_and_count_four_taps():
    model = _model(_system())
    held = _hw(model.rooms[0])

    for copied in (model.duplicate(), Model("copies", [r.duplicate() for r in model.rooms])):
        assert all(_hw(r) is held for r in copied.rooms)
        assert _taps(copied) == 4
    for names in ("A", "AB", "ABC"):
        assert _taps(_model(_system(), names)) == 4


def test_deepcopy_restores_protection_and_hb_rooms_copied_together_share_one_object():
    rooms = copy.deepcopy(_model(_system()).rooms)

    assert _hw(rooms[0]).is_read_only
    assert all(_hw(r) is _hw(rooms[0]) for r in rooms)


def test_a_distinct_installation_with_equal_settings_adds_its_own_taps():
    rooms = _rooms("AB")
    rooms[0].properties.ph_hvac.set_hot_water_system(_system())
    rooms[1].properties.ph_hvac.set_hot_water_system(_system())

    assert _taps(Model("m", rooms)) == 8


def test_removing_one_link_keeps_service_on_the_other_hb_rooms():
    model = _model(_system(), "AB")

    model.rooms[1].properties.ph_hvac.set_hot_water_system(None)

    assert _hw(model.rooms[1]) is None
    assert _taps(model) == 4
    assert [r["properties"]["ph_hvac"]["hot_water_system_id"] for r in _json(model)["rooms"]][1] is None


def test_assigning_a_non_system_or_a_blank_identifier_is_refused():
    props = RoomPhHvacProperties(None)
    with pytest.raises(TypeError):
        props.set_hot_water_system(PhHvacHotWaterTank())  # type: ignore
    blank = PhHotWaterSystem()
    blank.identifier = "  "
    with pytest.raises(ValueError, match="nonblank"):
        props.set_hot_water_system(blank)


# -----------------------------------------------------------------------------
# -- Identity and conflicts


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_two_different_systems_under_one_identifier_are_refused_in_either_order(order):
    first, second = _system(), _system()
    second.identifier = first.identifier
    second.number_tap_points = 2
    rooms = _rooms("AB")
    for room, system in zip(rooms, [(first, second)[i] for i in order]):
        room.properties.ph_hvac.set_hot_water_system(system)

    with pytest.raises(ValueError) as err:
        Model("m", rooms).properties.ph_hvac.hot_water_systems
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    assert "number_tap_points" in str(err.value)


def test_exporter_id_num_is_not_part_of_identity():
    first = _system()
    second = first.duplicate()
    second.id_num = 7

    assert first.has_same_configuration(second)
    assert distinct_hot_water_systems([("A", first), ("B", second)]) == [first]


def test_different_children_under_one_identifier_in_one_system_are_refused():
    system = _system()
    system.tank_2 = PhHvacHotWaterTank()
    system.tank_2.identifier = system.tank_1.identifier
    system.tank_2.storage_capacity = 150

    with pytest.raises(ValueError, match="different tanks, heaters or pipes"):
        distinct_hot_water_systems([("A", system)])


def test_a_trunk_and_a_branch_may_share_an_identifier_with_their_own_pipe_element():
    system = _system()
    trunk = list(system.distribution_piping)[0]
    branch = trunk.branches[0]
    trunk.pipe_element.identifier = trunk.identifier
    branch.pipe_element.identifier = branch.identifier

    (reloaded,) = _reload(_model(system)).properties.ph_hvac.hot_water_systems

    assert reloaded.durable_dict() == system.durable_dict()


def _hot_water_parts(system):
    trunk = list(system.distribution_piping)[0]
    branch = trunk.branches[0]
    return {
        "tank": system.tank_1,
        "heater": list(system.heaters)[0],
        "trunk": trunk,
        "branch": branch,
        "fixture": branch.fixtures[0],
        "recirculation": list(system.recirc_piping)[0],
    }


@pytest.mark.parametrize("a, b", itertools.combinations(sorted(_hot_water_parts(_system())), 2))
@pytest.mark.parametrize("inner_pipes_share", [False, True])
def test_any_other_two_parts_under_one_identifier_are_refused(a, b, inner_pipes_share):
    system = _system()
    parts = _hot_water_parts(system)
    parts[a].identifier = parts[b].identifier
    if inner_pipes_share:
        for name in ("trunk", "branch"):
            parts[name].pipe_element.identifier = parts[name].identifier

    with pytest.raises(ValueError, match="different tanks, heaters or pipes"):
        distinct_hot_water_systems([("A", system)])


@pytest.mark.parametrize("a, b", [("trunk", "branch"), ("branch", "trunk")])
@pytest.mark.parametrize("take", [lambda part: part, lambda part: part.pipe_element], ids=["owner", "inner pipe"])
def test_an_inner_pipe_may_not_share_an_identifier_with_another_run(a, b, take):
    system = _system()
    parts = _hot_water_parts(system)
    parts[a].pipe_element.identifier = take(parts[b]).identifier

    with pytest.raises(ValueError, match="different tanks, heaters or pipes"):
        distinct_hot_water_systems([("A", system)])


def test_one_fixture_given_to_two_branches_is_one_child_but_listed_twice_in_one_branch_is_refused():
    system = _system()
    trunk = list(system.distribution_piping)[0]
    second_branch = PhHvacPipeBranch()
    second_branch.add_fixture(trunk.branches[0].fixtures[0])
    trunk.add_branch(second_branch)
    assert distinct_hot_water_systems([("A", system)]) == [system]

    second_branch.add_fixture(trunk.branches[0].fixtures[0])
    with pytest.raises(ValueError, match="twice in one Trunk or Branch"):
        distinct_hot_water_systems([("A", system)])


# -----------------------------------------------------------------------------
# -- Tap points


def test_tap_points_keep_missing_zero_and_explicit_counts():
    system = _system()
    assert system.number_tap_points == 4  # -- Missing: the fixture pipes
    system.number_tap_points = 0
    assert system.number_tap_points == 0
    system.number_tap_points = "6"
    assert system.number_tap_points == 6
    system.number_tap_points = None
    assert system.number_tap_points == 4
    for bad in (-1, 2.5, True, "four"):
        with pytest.raises(ValueError, match="whole number"):
            system.number_tap_points = bad

    for value in (None, 0, 6):
        system.number_tap_points = value
        assert PhHotWaterSystem.from_dict(json.loads(json.dumps(system.to_dict()))).to_dict() == system.to_dict()


def test_an_empty_system_has_zero_taps():
    assert PhHotWaterSystem().number_tap_points == 0


# -----------------------------------------------------------------------------
# -- Transforms and prefix


def test_transforms_move_each_pipe_once_and_keep_identifiers():
    model = _model(_system())
    source = _hw(model.rooms[0])

    model.move(Vector3D(10, 0, 0))

    moved = _hw(model.rooms[0])
    assert moved.is_read_only and moved.identifier == source.identifier
    start = list(moved.distribution_piping)[0].pipe_element.segments[0].geometry.p
    assert (start.x, start.y, start.z) == (10, 0, 0)
    assert moved.total_distribution_pipe_length == pytest.approx(source.total_distribution_pipe_length)
    data = _json(model)
    assert len(data["properties"]["ph_hvac"]["hot_water_systems"]) == 1


def test_units_round_trip_scales_pipe_lengths_and_keeps_one_system():
    model = _model(_system())
    model.convert_to_units("Feet")
    model.convert_to_units("Meters")

    assert len(model.properties.ph_hvac.hot_water_systems) == 1
    trunk = list(_hw(model.rooms[0]).distribution_piping)[0]
    assert trunk.pipe_element.length == pytest.approx(3.0)
    assert trunk.pipe_element.segments[0].diameter_mm == pytest.approx(12.7)  # -- Never scales


def test_reflect_and_rotate_keep_one_system():
    model = _model(_system())
    model.reflect(Plane(Vector3D(1, 0, 0), Point3D(0, 0, 0)))
    model.rotate_xy(90, Point3D(0, 0, 0))

    assert len(model.properties.ph_hvac.hot_water_systems) == 1


def test_a_prefix_makes_a_new_installation_shared_by_the_copied_hb_rooms():
    model = _model(_system(), "AB")
    source = _hw(model.rooms[0])

    copies = [r.duplicate() for r in model.rooms]
    for room in copies:
        room.add_prefix("Copy")

    new = _hw(copies[0])
    assert new.identifier != source.identifier
    assert _hw(copies[1]).has_same_configuration(new)
    assert new.tank_1.identifier != source.tank_1.identifier
    assert list(new.heaters)[0].identifier != list(source.heaters)[0].identifier
    new_ids = {p.identifier for t in new.distribution_piping for b in t.branches for p in b.fixtures}
    old_ids = {p.identifier for t in source.distribution_piping for b in t.branches for p in b.fixtures}
    assert len(new_ids) == 4 and not new_ids & old_ids
    assert _taps(Model("both", list(model.rooms) + copies)) == 8


def test_a_blank_prefix_keeps_the_system():
    system = _system().as_read_only()
    assert system.prefixed(" ") is system


# -----------------------------------------------------------------------------
# -- v2 HBJSON


def test_v2_writes_each_system_once_and_reloads_one_shared_object():
    model = Model("m", list(_model(_system(), "AB").rooms) + _rooms("C"))
    system = _hw(model.rooms[0])

    data = _json(model)

    hvac = data["properties"]["ph_hvac"]
    assert [d["identifier"] for d in hvac["hot_water_systems"]] == [system.identifier]
    assert hvac["hot_water_systems"][0]["type"] == "PhHvacHotWaterSystemPh"
    links = [r["properties"]["ph_hvac"]["hot_water_system_id"] for r in data["rooms"]]
    assert links == [system.identifier, system.identifier, None]
    assert all("hot_water_system" not in r["properties"]["ph_hvac"] for r in data["rooms"])

    reloaded = Model.from_dict(data)
    assert _hw(reloaded.rooms[0]) is _hw(reloaded.rooms[1]) and _hw(reloaded.rooms[2]) is None
    assert _hw(reloaded.rooms[0]).has_same_configuration(system)
    assert _json(reloaded) == data


def _v2_data():
    return _json(_model(_system(), "AB"))


def _hvac(data):
    return data["properties"]["ph_hvac"]


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda d: d["rooms"][0]["properties"]["ph_hvac"].pop("hot_water_system_id"), "no 'hot_water_system_id'"),
        (lambda d: d["rooms"][0]["properties"]["ph_hvac"].update(hot_water_system_id="nope"), "does not define"),
        (lambda d: d["rooms"][0]["properties"]["ph_hvac"].update(hot_water_system_id=3), "identifier or null"),
        (lambda d: _hvac(d)["hot_water_systems"].append(dict(_hvac(d)["hot_water_systems"][0])), "twice"),
        (lambda d: _hvac(d).update(hot_water_systems={}), "must be a list"),
        (lambda d: _hvac(d)["hot_water_systems"][0].update(identifier=5), "not text"),
        (
            lambda d: [r["properties"]["ph_hvac"].update(hot_water_system_id=None) for r in d["rooms"]],
            "No HB Room uses",
        ),
        (
            lambda d: d["rooms"][0]["properties"]["ph_hvac"].update(hot_water_system=_hvac(d)["hot_water_systems"][0]),
            "must link",
        ),
    ],
)
def test_the_v2_reader_refuses_broken_links(edit, message):
    data = _v2_data()
    edit(data)

    with pytest.raises(Exception, match=message):
        Model.from_dict(data)


def test_a_link_whose_model_extension_is_missing_is_refused():
    data = _v2_data()
    data["properties"]["ph_hvac"] = None
    for rm in data["rooms"]:
        rm["properties"]["ph_hvac"].pop("ventilation_system_id")

    with pytest.raises(Exception, match="hot_water_system_id"):
        Model.from_dict(data)


def test_the_abridged_type_name_still_reads():
    data = _v2_data()
    _hvac(data)["hot_water_systems"][0]["type"] = "PhHvacHotWaterSystemAbridged"

    assert _hw(Model.from_dict(data).rooms[0]).number_tap_points == 4


def test_a_standalone_hb_room_embeds_its_system_and_refuses_a_detached_link():
    room = _model(_system(), "A").rooms[0]

    data = room.to_dict()
    assert data["properties"]["ph_hvac"]["hot_water_system"]["identifier"] == _hw(room).identifier
    assert _hw(Room.from_dict(data)).has_same_configuration(_hw(room))

    abridged = room.properties.ph_hvac.to_dict(abridged=True)["ph_hvac"]
    with pytest.raises(ValueError, match="needs its HB Model"):
        RoomPhHvacProperties.from_dict(abridged, None)


# -----------------------------------------------------------------------------
# -- v1 HBJSON


def _as_v1(data):
    return as_v1(data)


def test_v1_embedded_copies_load_as_one_shared_system():
    rooms = Model.from_dict(_as_v1(_v2_data())).rooms

    assert _hw(rooms[0]) is _hw(rooms[1]) and _hw(rooms[0]).is_read_only


def test_v1_copies_listing_the_same_pipes_under_new_identifiers_load_as_one_system():
    # -- v1 gave a copied HB Room a new system identifier and the same pipes. A pipe belongs to
    # -- one system, so equal systems listing the same pipes are one installation.
    data = _as_v1(_v2_data())
    copied = data["rooms"][1]["properties"]["ph_hvac"]["hot_water_system"]
    copied["identifier"] = "minted-by-v1-room-duplicate"
    copied["id_num"] = 3

    model = Model.from_dict(data)

    assert _hw(model.rooms[0]) is _hw(model.rooms[1])
    assert _taps(model) == 4
    assert len(_hvac(_json(model))["hot_water_systems"]) == 1


def test_v1_systems_without_pipes_under_different_identifiers_stay_separate():
    # -- A plant and tap count copied to each dwelling may be one installation each.
    plant = _system()
    plant.clear_distribution_piping()
    plant.clear_recirc_piping()
    plant.number_tap_points = 2
    data = _as_v1(_json(_model(plant, "AB")))
    data["rooms"][1]["properties"]["ph_hvac"]["hot_water_system"]["identifier"] = "second-dwelling"

    model = Model.from_dict(data)

    assert _hw(model.rooms[0]) is not _hw(model.rooms[1])
    assert _taps(model) == 4


def test_v1_different_systems_stay_two_and_conflicting_copies_are_refused():
    data = _as_v1(_v2_data())
    second = data["rooms"][1]["properties"]["ph_hvac"]["hot_water_system"]
    second["number_tap_points"] = 2
    with pytest.raises(Exception, match="Two different Hot Water Systems"):
        Model.from_dict(copy.deepcopy(data))

    second["identifier"] = "another-system"
    model = Model.from_dict(data)
    assert _hw(model.rooms[0]) is not _hw(model.rooms[1])
    assert _taps(model) == 6


def test_v1_and_v2_markers_must_not_mix():
    data = _as_v1(_v2_data())
    data["rooms"][0]["properties"]["ph_hvac"]["hot_water_system_id"] = "x"
    with pytest.raises(Exception, match="no 'format_version'"):
        Model.from_dict(data)

    data = _as_v1(_v2_data())
    _hvac(data)["hot_water_systems"] = []
    with pytest.raises(Exception, match="no 'format_version'"):
        Model.from_dict(data)


# -----------------------------------------------------------------------------
# -- Review round 1


def _repeat_first_fixture(system):
    branch = list(system.distribution_piping)[0].branches[0]
    branch.fixtures.append(branch.fixtures[0])
    return system


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_a_copy_listing_a_fixture_twice_is_refused_in_either_order(order):
    valid = _system()
    copies = (valid, _repeat_first_fixture(valid.duplicate()))

    with pytest.raises(ValueError, match="twice in one Trunk or Branch"):
        distinct_hot_water_systems([("A", copies[order[0]]), ("B", copies[order[1]])])


def test_a_standalone_hb_room_refuses_a_system_its_file_would_truncate():
    with pytest.raises(ValueError, match="twice in one Trunk or Branch"):
        _rooms("A")[0].properties.ph_hvac.set_hot_water_system(_repeat_first_fixture(_system()))


def test_recirculation_pipes_in_another_order_are_the_same_installation():
    system = _system()
    for length, temp in ((1.7, 55.3), (2.9, 51.1), (0.3, 58.7)):
        pipe = _pipe(length)
        pipe.segments[0].water_temp_c = temp
        system.add_recirc_piping(pipe)
    reordered = system.duplicate()
    reordered.clear_recirc_piping()
    for pipe in reversed(list(system.recirc_piping)):
        reordered.add_recirc_piping(pipe.duplicate())

    assert system.has_same_configuration(reordered)


def test_two_different_pipe_segments_under_one_identifier_are_refused():
    system = _system()
    trunk = list(system.distribution_piping)[0]
    segment = trunk.branches[0].fixtures[0].segments[0]
    other = trunk.pipe_element.segments[0]
    trunk.pipe_element.clear_segments()
    other.identifier = segment.identifier
    trunk.pipe_element.add_segment(other)

    with pytest.raises(ValueError, match="different tanks, heaters or pipes"):
        distinct_hot_water_systems([("A", system)])


def _other_heater(system):
    heater = PhHvacHotWaterHeaterElectric()
    heater.identifier = list(system.heaters)[0].identifier
    heater.percent_coverage = 0.5
    return heater


def _other_segment(system):
    segment = PhHvacPipeSegment(LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(1, 0, 0)))
    segment.identifier = list(system.recirc_piping)[0].segments[0].identifier
    return segment


@pytest.mark.parametrize(
    "add",
    [
        lambda s: s.add_heater(_other_heater(s)),
        lambda s: s.add_distribution_piping(_pipe(1.0), _key=list(s.distribution_piping)[0].identifier),
        lambda s: s.add_recirc_piping(_pipe(1.0), _key=list(s.recirc_piping)[0].identifier),
        lambda s: list(s.recirc_piping)[0].add_segment(_other_segment(s)),
    ],
)
def test_adding_a_different_child_under_a_stored_identifier_is_refused(add):
    system = _system()

    with pytest.raises(ValueError, match="share the identifier"):
        add(system)
    system.add_heater(list(system.heaters)[0].duplicate())  # -- An equal heater again is fine
    with pytest.raises(ValueError, match="listed twice"):  # -- An equal pipe again is not: it counts
        system.add_recirc_piping(list(system.recirc_piping)[0].duplicate())


def test_a_file_with_two_different_heaters_under_one_identifier_is_refused():
    data = _system().to_dict()
    (heater,) = data["heaters"].values()
    data["heaters"]["another-key"] = dict(heater, percent_coverage=0.5)

    with pytest.raises(ValueError, match="share the identifier"):
        PhHotWaterSystem.from_dict(data)


def test_a_trunk_made_around_a_bare_branch_or_fixture_is_the_same_on_every_build():
    branch = list(_system().distribution_piping)[0].branches[0]
    fixture = branch.fixtures[0]
    built = []
    for _ in range(2):
        system = PhHotWaterSystem()
        system.add_distribution_piping(branch.duplicate())
        system.add_distribution_piping(fixture.duplicate())
        built.append(system.to_dict()["distribution_piping"])

    assert built[0] == built[1] and len(built[0]) == 2


def test_rotate_reflect_and_units_move_every_pipe_with_the_hb_rooms():
    model = _model(_system(), "A")
    model.rotate_xy(90, Point3D(0, 0, 0))
    trunk = list(_hw(model.rooms[0]).distribution_piping)[0]
    end = trunk.pipe_element.segments[0].geometry.p2
    assert (round(end.x, 9), round(end.y, 9)) == (0, 3)

    model.reflect(Plane(Vector3D(0, 1, 0), Point3D(0, 0, 0)))
    recirc = list(_hw(model.rooms[0]).recirc_piping)[0].segments[0].geometry.p2
    assert (round(recirc.x, 9), round(recirc.y, 9)) == (0, -3)

    model.convert_to_units("Feet")
    feet = list(_hw(model.rooms[0]).distribution_piping)[0].pipe_element
    assert feet.length == pytest.approx(3.0 / 0.3048)
    assert feet.segments[0].diameter_mm == pytest.approx(12.7)


# -----------------------------------------------------------------------------
# -- Review round 2


def test_one_trunk_stored_twice_under_different_keys_is_refused():
    system = _system()
    trunk = list(system.distribution_piping)[0]
    system.add_distribution_piping(trunk, _key="another-key")

    with pytest.raises(ValueError, match="among its Trunks"):
        distinct_hot_water_systems([("A", system)])


def test_a_format_2_file_missing_its_ventilation_list_is_still_refused():
    data = _v2_data()
    _hvac(data).pop("ventilation_systems")

    with pytest.raises(Exception, match="no 'ventilation_system_id'|must link"):
        for rm in data["rooms"]:
            rm["properties"]["ph_hvac"].pop("ventilation_system_id")
        Model.from_dict(data)


def test_a_district_heater_keeps_its_user_data_through_hbjson():
    from honeybee_phhvac.hot_water_devices import PhHvacHotWaterHeaterBuilder, PhHvacHotWaterHeaterDistrict

    heater = PhHvacHotWaterHeaterDistrict()
    heater.user_data = {"source": "plant"}

    assert PhHvacHotWaterHeaterBuilder.from_dict(heater.to_dict()).user_data == {"source": "plant"}


def test_three_hb_rooms_sharing_ventilation_and_hot_water_keep_one_definition_each():
    # -- The #75 combined regression: one definition per category, identical resolved references.
    from honeybee_phhvac.ventilation import PhVentilationSystem, Ventilator

    ventilator = Ventilator()
    ventilator.sensible_heat_recovery = 0.8
    vent = PhVentilationSystem.balanced_hrv(ventilator, display_name="ERV").as_read_only()
    model = _model(_system())
    for room in model.rooms:
        room.properties.ph_hvac.set_ventilation_system(vent)

    data = _json(model)
    reloaded = Model.from_dict(data)

    hvac = _hvac(data)
    assert [len(hvac["ventilation_systems"]), len(hvac["hot_water_systems"])] == [1, 1]
    rooms = [r["properties"]["ph_hvac"] for r in data["rooms"]]
    assert all(r["ventilation_system_id"] == vent.identifier for r in rooms)
    assert all(r["hot_water_system_id"] == _hw(model.rooms[0]).identifier for r in rooms)
    for attr in ("ventilation_system", "hot_water_system"):
        held = [getattr(r.properties.ph_hvac, attr) for r in reloaded.rooms]
        assert all(h is held[0] for h in held) and held[0].is_read_only
    standalone = Room.from_dict(reloaded.rooms[2].to_dict())  # -- Complete standalone data
    assert standalone.properties.ph_hvac.hot_water_system.number_tap_points == 4
    assert standalone.properties.ph_hvac.ventilation_system.has_same_configuration(vent)


# -----------------------------------------------------------------------------
# -- Review round 3


def test_a_read_only_system_is_still_checked_when_assigned():
    with pytest.raises(ValueError, match="twice in one Trunk or Branch"):
        _rooms("A")[0].properties.ph_hvac.set_hot_water_system(_repeat_first_fixture(_system()).as_read_only())


def test_recirculation_hours_do_not_depend_on_pipe_order():
    hours = []
    for order in ((0.1, 0.2, 0.3), (0.3, 0.2, 0.1)):
        system = PhHotWaterSystem()
        for length in order:
            pipe = _pipe(length)
            pipe.segments[0].daily_period = 12.5
            system.add_recirc_piping(pipe)
        hours.append((system.recirc_hours, system.recirc_temp))

    assert hours[0] == hours[1]


def test_one_segment_twice_in_a_pipe_is_refused():
    system = _system()
    pipe = list(system.recirc_piping)[0]
    (first,) = pipe.segments
    extra = first.duplicate()
    extra.identifier = "temporary"
    pipe.add_segment(extra)
    extra.identifier = first.identifier  # -- Renamed after it was stored: a file keeps one

    with pytest.raises(ValueError, match="twice"):
        distinct_hot_water_systems([("A", system)])


def test_an_equal_replacement_never_hides_a_stored_childs_conflict():
    system = _system()
    trunk = list(system.distribution_piping)[0]
    replacement = trunk.duplicate()
    _repeat_first_fixture(system)  # -- The stored Trunk, or the incoming one: either order is refused

    with pytest.raises(ValueError, match="listed twice"):
        system.add_distribution_piping(replacement)


def test_recirculation_hours_round_half_up_from_exact_sums():
    system = PhHotWaterSystem()
    for length in (1.0, 1.1, 4.4):
        pipe = _pipe(length)
        pipe.segments[0].daily_period = 12.5
        pipe.segments[0].water_temp_c = 55.0
        system.add_recirc_piping(pipe)

    assert system.recirc_hours == 13 and system.recirc_temp == pytest.approx(55.0)
