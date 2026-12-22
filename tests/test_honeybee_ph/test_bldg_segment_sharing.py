"""Building Segments shared between HB Rooms: read-only values, membership and the HBJSON format."""

import json
import pickle
import uuid
from copy import deepcopy

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import LineSegment3D, Point3D, Vector3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment, group_hb_rooms_by_bldg_segment
from honeybee_ph.properties.model import ModelPhProperties
from honeybee_ph_utils.read_only import Freezable, ReadOnlyDict, ReadOnlyError, ReadOnlyList, is_read_only


def _room(name, x=0.0):
    return Room.from_box(name, 3, 3, 3, origin=Point3D(x, 0, 0))


def _nodes(obj, seen=None):
    """Every object reachable from obj, except immutable values."""
    seen = {} if seen is None else seen
    if isinstance(obj, (type(None), bool, int, float, str, uuid.UUID, type)) or id(obj) in seen:
        return seen
    seen[id(obj)] = obj
    if isinstance(obj, dict):
        children = list(obj.values())
    elif isinstance(obj, (list, tuple)):
        children = list(obj)
    else:
        children = list(vars(obj).values())
    for child in children:
        _nodes(child, seen)
    return seen


def _populated_segment():
    segment = BldgSegment()
    segment.display_name = "Block A"
    segment.num_dwelling_units = 12
    segment.user_data = {"notes": ["a"], "nested": {"k": [1]}}
    segment.site.climate.monthly_temps.air_temps.january = -3.0
    segment.site.user_data["source"] = ["epw"]
    segment.phi_certification.attributes.building_use_type = "21-SCHOOL"
    segment.phius_certification.building_status = 2
    return segment


# ---------------------------------------------------------------------------------------------------------------------
# -- Protection


def test_every_object_a_room_segment_holds_is_read_only():
    room = _room("A")
    room.properties.ph.ph_bldg_segment = _populated_segment()

    nodes = _nodes(room.properties.ph.ph_bldg_segment).values()
    assert len(nodes) > 50
    for node in nodes:
        assert isinstance(node, (Freezable, ReadOnlyList, ReadOnlyDict)), type(node)
        assert is_read_only(node), type(node)
        if isinstance(node, Freezable):
            with pytest.raises(ReadOnlyError, match="duplicate"):
                node.user_data_or_any_attribute = 1


def test_assigning_a_segment_never_freezes_or_shares_the_callers_objects():
    segment = _populated_segment()
    room = _room("A")
    room.properties.ph.ph_bldg_segment = segment

    caller_nodes = _nodes(segment)
    room_nodes = _nodes(room.properties.ph.ph_bldg_segment)
    assert not set(caller_nodes) & set(room_nodes)
    assert not any(is_read_only(node) for node in caller_nodes.values())

    # -- Later edits to the caller's segment never reach the HB Room
    segment.num_dwelling_units = 1
    segment.user_data["notes"].append("b")
    assert room.properties.ph.ph_bldg_segment.num_dwelling_units == 12
    assert room.properties.ph.ph_bldg_segment.user_data["notes"] == ["a"]


def test_duplicate_of_a_room_segment_is_fully_editable_and_keeps_the_identifier():
    room = _room("A")
    room.properties.ph.ph_bldg_segment = _populated_segment()
    shared = room.properties.ph.ph_bldg_segment

    edited = shared.duplicate()
    assert edited.identifier == shared.identifier
    assert not edited.is_read_only
    assert not any(is_read_only(node) for node in _nodes(edited).values())
    assert not set(_nodes(edited)) & set(_nodes(shared))
    assert edited.has_same_configuration(shared)

    edited.site.climate.monthly_temps.air_temps.january = 5.0
    edited.user_data["nested"]["k"].append(2)
    assert shared.site.climate.monthly_temps.air_temps.january == -3.0
    assert shared.user_data["nested"]["k"] == [1]
    assert not edited.has_same_configuration(shared)


def test_as_read_only_is_idempotent_and_shares_one_object():
    shared = BldgSegment().as_read_only()
    assert shared.as_read_only() is shared
    rooms = [_room(str(i)) for i in range(3)]
    for rm in rooms:
        rm.properties.ph.ph_bldg_segment = shared
    assert all(rm.properties.ph.ph_bldg_segment is shared for rm in rooms)


def test_a_room_always_has_a_segment():
    room = _room("A")
    with pytest.raises(TypeError, match="Every HB Room belongs to a Building Segment"):
        room.properties.ph.ph_bldg_segment = None
    assert room.properties.ph.ph_bldg_segment.is_read_only


def test_deprecated_summer_bypass_setter_on_a_room_segment_points_to_the_edit_path():
    room = _room("A")
    with pytest.raises(ReadOnlyError, match="duplicate"):
        room.properties.ph.ph_bldg_segment.summer_hrv_bypass_mode = 2


# ---------------------------------------------------------------------------------------------------------------------
# -- Membership


def test_independently_initialized_rooms_keep_their_own_segments():
    rooms = [_room(str(i), 4.0 * i) for i in range(4)]
    groups = group_hb_rooms_by_bldg_segment(rooms)

    # -- Four default segments with equal values stay four memberships
    assert len(groups) == 4
    assert len(set(seg.identifier for seg, _ in groups)) == 4

    shared = BldgSegment().as_read_only()
    for rm in rooms:
        rm.properties.ph.ph_bldg_segment = shared
    assert [(seg, [r.identifier for r in rms]) for seg, rms in group_hb_rooms_by_bldg_segment(rooms)] == [
        (shared, ["0", "1", "2", "3"])
    ]


def test_groups_follow_the_order_the_rooms_first_use_them():
    a, b = BldgSegment().as_read_only(), BldgSegment().as_read_only()
    rooms = [_room(str(i), 4.0 * i) for i in range(4)]
    for rm, seg in zip(rooms, [b, a, b, a]):
        rm.properties.ph.ph_bldg_segment = seg
    groups = group_hb_rooms_by_bldg_segment(rooms)
    assert [seg for seg, _ in groups] == [b, a]
    assert [[r.identifier for r in rms] for _, rms in groups] == [["0", "2"], ["1", "3"]]


def test_two_groups_with_one_label_stay_two_segments():
    a, b = BldgSegment(), BldgSegment()
    a.display_name = b.display_name = "Building"
    rooms = [_room("0"), _room("1", 4.0)]
    rooms[0].properties.ph.ph_bldg_segment = a
    rooms[1].properties.ph.ph_bldg_segment = b
    assert len(Model("m", rooms).properties.ph.bldg_segments) == 2


def test_conflicting_copies_are_refused_before_either_is_chosen():
    shared = BldgSegment().as_read_only()
    edited = shared.duplicate()
    edited.num_dwelling_units = 7
    rooms = [_room("0"), _room("1", 4.0)]
    rooms[0].properties.ph.ph_bldg_segment = shared
    rooms[1].properties.ph.ph_bldg_segment = edited

    with pytest.raises(ValueError, match="Two different Building Segments share the identifier") as error:
        group_hb_rooms_by_bldg_segment(rooms)
    assert "HB Room '0'" in str(error.value) and "HB Room '1'" in str(error.value)


def test_room_prefix_and_transforms_keep_the_segment():
    shared = BldgSegment().as_read_only()
    room = _room("A")
    room.properties.ph.ph_bldg_segment = shared
    room.add_prefix("Copy")
    room.move(Vector3D(5, 0, 0))
    room.rotate_xy(30, Point3D(0, 0, 0))
    room.scale(2.0)
    # -- Prefixing HB Rooms never means "certify separately"
    assert room.properties.ph.ph_bldg_segment is shared


# ---------------------------------------------------------------------------------------------------------------------
# -- Durable content


def _strip_child_identifiers(seg_dict):
    """Write a segment the way older versions did: without identifiers on its nested objects."""

    def strip(d):
        for value in d.values():
            if isinstance(value, dict):
                value.pop("identifier", None)
                value.pop("display_name", None)
                strip(value)

    strip(seg_dict)
    return seg_dict


def test_two_loads_of_a_legacy_segment_are_the_same_configuration():
    seg_dict = _strip_child_identifiers(_populated_segment().to_dict())
    first = BldgSegment.from_dict(json.loads(json.dumps(seg_dict)))
    second = BldgSegment.from_dict(json.loads(json.dumps(seg_dict)))

    assert first.site.identifier != second.site.identifier
    assert first.has_same_configuration(second)


def test_standalone_rooms_with_one_legacy_segment_save_as_one_model():
    room = _room("A")
    room_dict = room.to_dict()
    room_dict["properties"]["ph"]["ph_bldg_segment"] = _strip_child_identifiers(_populated_segment().to_dict())

    rooms = [Room.from_dict(json.loads(json.dumps(room_dict))) for _ in range(2)]
    rooms[1].identifier = "B"
    data = Model("m", rooms).to_dict()

    assert len(data["properties"]["ph"]["building_segments"]) == 1
    restored = Model.from_dict(data)
    assert restored.rooms[0].properties.ph.ph_bldg_segment is restored.rooms[1].properties.ph.ph_bldg_segment


def test_a_display_name_given_to_a_nested_object_is_durable():
    shared = BldgSegment().as_read_only()
    renamed = shared.duplicate()
    renamed.site.climate.display_name = "Other climate"
    assert not renamed.has_same_configuration(shared)


# ---------------------------------------------------------------------------------------------------------------------
# -- HBJSON


def _model_dict():
    shared = BldgSegment().as_read_only()
    other = BldgSegment().as_read_only()
    rooms = [_room("0"), _room("1", 4.0), _room("2", 8.0)]
    for rm, seg in zip(rooms, [shared, shared, other]):
        rm.properties.ph.ph_bldg_segment = seg
    return json.loads(json.dumps(Model("m", rooms).to_dict())), shared, other


def _thermal_bridge_dict():
    line = LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(1, 0, 0))
    return PhThermalBridge("x", line).to_dict()


def _as_v1(data):
    ph = data["properties"]["ph"]
    foundations = {d["identifier"]: d for d in ph.pop("foundations", [])}
    for key in ("format_version", "thermal_bridges", "thermal_bridge_collections"):
        ph.pop(key)
    ph["bldg_segments"] = ph.pop("building_segments")
    for rm in data["rooms"]:
        rm["properties"]["ph"].pop("thermal_bridge_collection_id")
        rm_ph = rm["properties"]["ph"]
        rm_ph["ph_foundations"] = [foundations[k] for k in rm_ph.pop("ph_foundation_ids", [])]
    return data


def test_v2_writes_each_segment_once_and_reloads_it_shared_and_read_only():
    data, shared, other = _model_dict()
    ph = data["properties"]["ph"]
    assert [d["identifier"] for d in ph["building_segments"]] == [shared.identifier, other.identifier]
    assert [rm["properties"]["ph"]["ph_bldg_segment_id"] for rm in data["rooms"]] == [
        shared.identifier,
        shared.identifier,
        other.identifier,
    ]

    restored = Model.from_dict(data)
    segments = [rm.properties.ph.ph_bldg_segment for rm in restored.rooms]
    assert segments[0] is segments[1] and segments[0].is_read_only
    assert segments[0].has_same_configuration(shared) and segments[2].has_same_configuration(other)
    assert json.loads(json.dumps(Model.from_dict(json.loads(json.dumps(restored.to_dict()))).to_dict())) == data


@pytest.mark.parametrize("v1", [False, True])
def test_a_link_to_a_lost_segment_is_refused(v1):
    data, shared, _ = _model_dict()
    data = _as_v1(data) if v1 else data
    data["properties"]["ph"]["bldg_segments" if v1 else "building_segments"].pop(0)
    with pytest.raises(Exception, match="does not define"):
        Model.from_dict(data)


def test_a_v1_room_without_a_link_keeps_its_own_default_segment():
    data = _as_v1(_model_dict()[0])
    data["rooms"][2]["properties"]["ph"].pop("ph_bldg_segment_id")
    data["properties"]["ph"]["bldg_segments"].pop(1)

    restored = Model.from_dict(data)
    segments = [rm.properties.ph.ph_bldg_segment for rm in restored.rooms]
    assert segments[0] is segments[1]
    assert segments[2] is not segments[0] and segments[2].is_read_only


def _v1_with_embedded_segment(link):
    """A v1 file whose last HB Room embeds its segment, which only that HB Room defines when it has no link."""
    data = _as_v1(_model_dict()[0])
    rm_ph = data["rooms"][2]["properties"]["ph"]
    seg_dict = data["properties"]["ph"]["bldg_segments"][1]
    seg_dict.update(name="Annex", is_certified=False)
    rm_ph["ph_bldg_segment"] = json.loads(json.dumps(seg_dict))
    if not link:
        rm_ph.pop("ph_bldg_segment_id")
        data["properties"]["ph"]["bldg_segments"].pop(1)
    return data


def test_a_v1_room_that_embeds_its_segment_without_a_link_uses_it():
    data = _v1_with_embedded_segment(link=False)
    embedded = data["rooms"][2]["properties"]["ph"]["ph_bldg_segment"]
    # -- A second HB Room that embeds an equal copy joins the same segment
    data["rooms"][1]["properties"]["ph"].update(ph_bldg_segment=dict(embedded), ph_bldg_segment_id=None)

    segments = [rm.properties.ph.ph_bldg_segment for rm in Model.from_dict(data).rooms]
    assert segments[2].identifier == embedded["identifier"]
    assert (segments[2].display_name, segments[2].is_certified) == ("Annex", False)
    assert segments[1] is segments[2] and segments[2].is_read_only


def test_a_v1_link_is_resolved_by_a_segment_another_room_embeds():
    data = _v1_with_embedded_segment(link=False)
    embedded = data["rooms"][2]["properties"]["ph"]["ph_bldg_segment"]
    data["rooms"][0]["properties"]["ph"]["ph_bldg_segment_id"] = embedded["identifier"]

    segments = [rm.properties.ph.ph_bldg_segment for rm in Model.from_dict(data).rooms]
    assert segments[0] is segments[2]


@pytest.mark.parametrize("has_identifier", [True, False])
def test_a_v1_embedded_segment_must_agree_with_the_linked_one(has_identifier):
    data = _v1_with_embedded_segment(link=True)
    embedded = data["rooms"][2]["properties"]["ph"]["ph_bldg_segment"]
    seg_id = embedded["identifier"]
    if not has_identifier:
        embedded.pop("identifier")
    assert Model.from_dict(data).rooms[2].properties.ph.ph_bldg_segment.identifier == seg_id

    embedded.update(name="Tower", is_certified=True)
    with pytest.raises(Exception, match="Tower.*Annex"):
        Model.from_dict(data)


def test_a_v1_room_that_links_to_one_segment_and_embeds_another_is_refused():
    data = _v1_with_embedded_segment(link=True)
    rm_ph = data["rooms"][2]["properties"]["ph"]
    rm_ph["ph_bldg_segment"]["identifier"] = "another"
    with pytest.raises(Exception, match="{}.*another".format(rm_ph["ph_bldg_segment_id"])):
        Model.from_dict(data)


@pytest.mark.parametrize("identifier", [None, ""])
def test_v1_embedded_segments_without_identifiers_stay_with_their_own_rooms(identifier):
    data = _v1_with_embedded_segment(link=False)
    annex, tower = data["rooms"][2]["properties"]["ph"], data["rooms"][1]["properties"]["ph"]
    data["rooms"][0]["properties"]["ph"].pop("ph_bldg_segment_id")  # -- Neither a link nor an embedded segment
    tower["ph_bldg_segment_id"] = identifier
    tower["ph_bldg_segment"] = dict(annex["ph_bldg_segment"], name="Tower", identifier=identifier)
    annex["ph_bldg_segment"].update(identifier=identifier, thermal_bridges={"x": _thermal_bridge_dict()})

    for model in (Model.from_dict(data), Model.from_dict(Model.from_dict(data).to_dict())):
        room_phs = [rm.properties.ph for rm in model.rooms]
        assert [ph.ph_bldg_segment.display_name for ph in room_phs][1:] == ["Tower", "Annex"]
        assert len({ph.ph_bldg_segment.identifier for ph in room_phs}) == 3
        assert [len(ph.thermal_bridges) for ph in room_phs] == [0, 0, 1]


def test_two_v1_rooms_that_embed_different_copies_of_a_segment_are_both_named():
    data = _v1_with_embedded_segment(link=False)
    embedded = data["rooms"][2]["properties"]["ph"]["ph_bldg_segment"]
    data["rooms"][1]["properties"]["ph"].update(
        ph_bldg_segment=dict(embedded, is_certified=True), ph_bldg_segment_id=embedded["identifier"]
    )
    with pytest.raises(Exception, match="HB Room 2 .*in HB Room 1"):
        Model.from_dict(data)


def test_a_v2_room_with_an_embedded_segment_is_refused():
    data = _model_dict()[0]
    data["rooms"][0]["properties"]["ph"]["ph_bldg_segment"] = data["properties"]["ph"]["building_segments"][0]
    with pytest.raises(Exception, match="not embed it"):
        Model.from_dict(data)
    # -- The Thermal Bridge reader can be called on its own
    with pytest.raises(ValueError, match="not embed it"):
        ModelPhProperties.load_room_thermal_bridges_from_dict(
            data["properties"]["ph"], [rm["properties"]["ph"] for rm in data["rooms"]]
        )


def test_a_v2_room_without_a_link_is_refused():
    data = _model_dict()[0]
    data["rooms"][2]["properties"]["ph"].pop("ph_bldg_segment_id")
    with pytest.raises(Exception, match="no .ph_bldg_segment_id."):
        Model.from_dict(data)


def test_an_unused_v2_segment_is_refused():
    data = _model_dict()[0]
    data["properties"]["ph"]["building_segments"].append(BldgSegment().to_dict())
    with pytest.raises(Exception, match="No HB Room uses Building Segments"):
        Model.from_dict(data)


def test_a_repeated_v2_segment_is_refused_even_when_equal():
    data = _model_dict()[0]
    segments = data["properties"]["ph"]["building_segments"]
    segments.append(dict(segments[0]))
    with pytest.raises(Exception, match="twice"):
        Model.from_dict(data)

    # -- v1 writers could repeat an equal segment
    restored = Model.from_dict(_as_v1(data))
    assert restored.rooms[0].properties.ph.ph_bldg_segment is restored.rooms[1].properties.ph.ph_bldg_segment


def test_standalone_room_round_trip_and_missing_segment():
    room = _room("A")
    room.properties.ph.ph_bldg_segment = _populated_segment()
    room_dict = json.loads(json.dumps(room.to_dict()))

    restored = Room.from_dict(room_dict)
    assert restored.properties.ph.ph_bldg_segment.is_read_only
    assert restored.properties.ph.ph_bldg_segment.has_same_configuration(room.properties.ph.ph_bldg_segment)

    # -- Very old standalone HB Rooms have no segment: they keep their own default one
    room_dict["properties"]["ph"].pop("ph_bldg_segment")
    restored = Room.from_dict(room_dict)
    assert restored.properties.ph.ph_bldg_segment.is_read_only
    assert restored.properties.ph.ph_bldg_segment.identifier != room.properties.ph.ph_bldg_segment.identifier


# ---------------------------------------------------------------------------------------------------------------------
# -- Review round 1 (PR #205)


def test_a_deep_copied_room_keeps_its_segment_read_only():
    room = _room("A")
    room.properties.ph.ph_bldg_segment = BldgSegment()
    copied = deepcopy(room)
    first, second = copied.duplicate(), copied.duplicate()
    assert first.properties.ph.ph_bldg_segment.is_read_only
    assert first.properties.ph.ph_bldg_segment is second.properties.ph.ph_bldg_segment


def test_extra_attributes_are_never_frozen_for_the_caller_or_left_frozen_in_a_copy():
    segment = BldgSegment()
    extra = BldgSegment()  # -- Any caller-owned object stored as an extra attribute
    segment.site.climate.extension = extra
    segment.site.climate.ground.extra = [1]

    shared = segment.as_read_only()
    assert not extra.is_read_only and shared.site.climate.extension is not extra
    extra.num_dwelling_units = 3

    edited = shared.duplicate()
    edited.site.climate.ground.extra.append(2)
    edited.site.climate.extension.num_dwelling_units = 4
    assert shared.site.climate.ground.extra == [1]


def test_identifiers_in_user_data_are_part_of_the_configuration():
    a, b = BldgSegment(), BldgSegment()
    b.identifier = a.identifier
    a.site.user_data = {"identifier": "a"}
    b.site.user_data = {"identifier": "b"}
    assert not a.has_same_configuration(b)
    b.site.user_data = {"identifier": None}
    assert not a.has_same_configuration(b)


def test_a_segment_without_an_identifier_is_refused():
    segment = BldgSegment()
    segment.identifier = ""
    room = _room("A")
    room.properties.ph.ph_bldg_segment = segment
    with pytest.raises(ValueError, match="without an identifier"):
        group_hb_rooms_by_bldg_segment([room])


@pytest.mark.parametrize("damage", ["remove", "empty"])
def test_a_v2_room_without_ph_properties_is_refused(damage):
    data = _model_dict()[0]
    if damage == "remove":
        data["rooms"][2]["properties"].pop("ph")
    else:
        data["rooms"][2]["properties"]["ph"] = {}
    with pytest.raises(Exception, match="no 'ph_bldg_segment_id'"):
        Model.from_dict(data)


def test_phi_user_data_pickles_with_the_model():
    segment = BldgSegment()
    segment.phi_certification.user_data = {"note": ["kept"]}
    room = _room("A")
    room.properties.ph.ph_bldg_segment = segment
    data = pickle.loads(pickle.dumps(Model("m", [room]).to_dict()))
    assert data["properties"]["ph"]["building_segments"][0]["phi_certification"]["user_data"] == {"note": ["kept"]}


def test_the_older_two_argument_room_apply_still_resolves_the_segment():
    shared = BldgSegment().as_read_only()
    room = _room("A")
    room.properties.ph.apply_properties_from_dict(
        {"ph_bldg_segment_id": shared.identifier}, {shared.identifier: shared}
    )
    assert room.properties.ph.ph_bldg_segment is shared
    with pytest.raises(ValueError, match="not given"):
        room.properties.ph.apply_properties_from_dict({"ph_bldg_segment_id": "missing"}, {})


def test_climate_conversion_assumptions_are_part_of_the_configuration():
    from honeybee_ph.site import ClimateProvenance

    a, b = BldgSegment(), BldgSegment()
    b.identifier = a.identifier
    a.site.climate.provenance = ClimateProvenance(assumptions={"method": {"identifier": "A"}})
    b.site.climate.provenance = ClimateProvenance(assumptions={"method": {"identifier": "B"}})
    a.site.climate.provenance.identifier = b.site.climate.provenance.identifier
    assert not a.has_same_configuration(b)


def test_a_climate_named_like_its_given_identifier_is_part_of_the_configuration():
    a, b = BldgSegment(), BldgSegment()
    b.identifier = a.identifier
    for seg, station in ((a, "Station_A"), (b, "Station_B")):
        seg.site.climate.identifier = station
        seg.site.climate.display_name = station
    assert not a.has_same_configuration(b) and not b.has_same_configuration(a)
