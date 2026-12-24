"""Thermal Bridges shared between HB Rooms: the collection, HB Room and HB Model contracts."""

import json
import pickle
from copy import deepcopy
from uuid import uuid4

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import LineSegment3D, Plane, Point3D, Polyline3D, Vector3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection


def bridge(key="edge", length=3):
    obj = PhThermalBridge(key, LineSegment3D.from_end_points(Point3D(), Point3D(length, 0, 0)))
    obj.user_data = {"notes": ["original"]}
    return obj


def four_rooms(overlap=False):
    """Four HB Rooms in one segment sharing {base, edge}. With overlap, R3 also has 'extra'."""
    rooms = [Room.from_box("R{}".format(i), origin=Point3D(5 * i, 0, 0)) for i in range(4)]
    shared = ThermalBridgeCollection([bridge(), bridge("base")])
    segment = BldgSegment()
    for room in rooms:
        room.properties.ph.ph_bldg_segment = segment
        room.properties.ph.thermal_bridges = shared
    if overlap:
        rooms[-1].properties.ph.thermal_bridges = shared.with_added([bridge("extra")])
    return Model("Four", rooms)


def round_trip(model):
    return Model.from_dict(json.loads(json.dumps(model.to_dict())))


def as_v1(model_dict):
    """Rewrite a v2 Model dict the way Honeybee-PH 1.x stored it: runs on the segment, no format version."""
    ph = model_dict["properties"]["ph"]
    foundations = {d["identifier"]: d for d in ph.pop("foundations")}
    definitions = {d["identifier"]: d for d in ph.pop("thermal_bridges")}
    collections = {c["identifier"]: c for c in ph.pop("thermal_bridge_collections")}
    del ph["format_version"]
    ph["bldg_segments"] = ph.pop("building_segments")
    segments = {s["identifier"]: s for s in ph["bldg_segments"]}
    for rm in model_dict["rooms"]:
        rm_ph = rm["properties"]["ph"]
        rm_ph["ph_foundations"] = [foundations[k] for k in rm_ph.pop("ph_foundation_ids")]
        key = rm_ph.pop("thermal_bridge_collection_id")
        runs = segments[rm_ph["ph_bldg_segment_id"]].setdefault("thermal_bridges", {})
        for run_id in collections[key]["thermal_bridge_ids"] if key else []:
            runs[run_id] = definitions[run_id]
    return model_dict


# -- The collection ---------------------------------------------------------------------


def test_runs_are_read_only_snapshots():
    original = bridge(uuid4())
    key = str(original.identifier)
    collection = ThermalBridgeCollection([original])
    held = collection[key]
    original.user_data["notes"].append("mutated")
    original.psi_value = 1
    held.user_data["notes"].append("leak")
    held.group_type.value = 16

    assert held.user_data == {"notes": ["original"]}
    assert held.psi_value == 0.1 and held.group_type.number == 15
    with pytest.raises(AttributeError, match="read-only"):
        held.quantity = 2
    with pytest.raises(TypeError):
        collection[key] = original


def test_duplicate_of_a_held_run_is_complete_and_editable():
    source = PhThermalBridge("full", Polyline3D((Point3D(), Point3D(1, 0, 0), Point3D(1, 2, 0))))
    source.id_num = 7
    source.display_name = "Corner"
    source.quantity = 2
    source.group_type = 16
    source.psi_value = 0.05
    source.fRsi_value = 0.8
    source.is_interior_pipe = True
    source.user_data = {"a": [1]}
    held = ThermalBridgeCollection([source])["full"]

    editable = held.duplicate()
    editable.psi_value = 0.2
    editable.user_data["a"].append(2)

    assert held.to_dict() == source.to_dict()
    assert type(editable) is PhThermalBridge
    assert editable.to_dict() == dict(source.to_dict(), psi_value=0.2, user_data={"a": [1, 2]})
    assert held.psi_value == 0.05 and held.user_data == {"a": [1]}


def test_identifiers_survive_json_as_written():
    uid = uuid4()
    odd = "a,b!"  # -- Honeybee's identifier cleaner reduces this to 'ab'
    collection = ThermalBridgeCollection([bridge(uid), bridge(odd)])
    restored = ThermalBridgeCollection.from_dict(json.loads(json.dumps(collection.to_dict())))

    assert set(collection) == set(restored) == {str(uid), "ab"}
    assert uid in collection and odd in collection
    assert restored.identifier == collection.identifier


def test_identifier_follows_membership_only():
    a, b = bridge("a"), bridge("b")
    ab = ThermalBridgeCollection([a, b])

    assert ThermalBridgeCollection([b, a]).identifier == ab.identifier
    assert ThermalBridgeCollection([a]).identifier != ab.identifier
    assert ThermalBridgeCollection().identifier is None
    assert not ThermalBridgeCollection()


def test_with_added_union_and_without():
    first = ThermalBridgeCollection([bridge("a"), bridge("b")])
    other = ThermalBridgeCollection([bridge("c")])

    combined = first.with_added(other)
    assert set(combined) == {"a", "b", "c"}
    assert combined["a"] is first["a"]
    assert first.with_added([first["a"]]) is first
    assert combined.with_added([bridge("a")]) is combined  # -- An equal run is the same run
    assert ThermalBridgeCollection.union([first, combined, first]) is combined
    assert ThermalBridgeCollection.union([]) is not None and not ThermalBridgeCollection.union([])

    assert set(combined.without(["c", "missing"])) == {"a", "b"}
    assert combined.without(["missing"]) is combined
    assert len(first) == 2 and len(other) == 1


def test_two_different_runs_with_one_identifier_conflict():
    changed = bridge()
    changed.quantity = 2
    collection = ThermalBridgeCollection([bridge()])

    with pytest.raises(ValueError, match="Two different Thermal Bridges share the identifier 'edge'"):
        collection.with_added([changed])
    with pytest.raises(Exception, match="share the identifier"):
        ThermalBridgeCollection.union([collection, ThermalBridgeCollection([changed])])


def test_wrong_input_types_are_refused():
    with pytest.raises(TypeError, match="Expected a PhThermalBridge"):
        ThermalBridgeCollection(["edge"])
    with pytest.raises(ValueError, match="Unknown Thermal Bridge transform"):
        ThermalBridgeCollection([bridge()]).transformed("explode")
    with pytest.raises(TypeError, match="text prefix"):
        ThermalBridgeCollection([bridge()]).prefixed(None)


def test_polyline_round_trip_and_transform():
    tb = bridge()
    tb.geometry = Polyline3D((Point3D(), Point3D(1, 0, 0), Point3D(1, 2, 0)))
    collection = ThermalBridgeCollection([tb])
    restored = ThermalBridgeCollection.from_dict(json.loads(json.dumps(collection.to_dict())))

    assert restored["edge"].length == 3
    assert restored.transformed("move", Vector3D(1, 0, 0))["edge"].geometry.vertices[-1] == Point3D(2, 2, 0)


# -- Prefixes: physical copies -----------------------------------------------------------


def test_prefix_derives_the_same_ids_in_every_runtime():
    source = ThermalBridgeCollection([bridge(), bridge("base")])

    # -- Fixed values: Rhino 8's IronPython 2.7.12 produces the same identifiers.
    assert source.identifier == "6328c1aa-e460-5840-85eb-f0d68f334be6"
    assert "41dbe89f-dc7f-5eb8-ad2d-148e8cd2e6fc" in source.prefixed("B")
    assert "54652acb-726f-5d65-ae9c-051cce395264" in source.prefixed("Étage_二")
    assert source.prefixed("B").to_dict() == source.prefixed("B").to_dict()
    assert set(source.prefixed("B")).isdisjoint(source.prefixed("C"))
    assert source.prefixed("  ") is source and source.prefixed("") is source
    assert not ThermalBridgeCollection().prefixed("B")
    # -- Hex-encoded fields: 'a' + 'b_c' never collides with 'a_b' + 'c'.
    assert set(ThermalBridgeCollection([bridge("c")]).prefixed("a_b")).isdisjoint(
        ThermalBridgeCollection([bridge("b_c")]).prefixed("a")
    )


def test_prefixed_overlapping_rooms_keep_their_shared_runs_shared():
    model = four_rooms(overlap=True)
    original = model.rooms[0].properties.ph.thermal_bridges
    copy = model.duplicate()
    copy.move(Vector3D(20, 0, 0))
    copy.add_prefix("B")
    a, b, c, d = [r.properties.ph.thermal_bridges for r in copy.rooms]

    assert a.identifier == b.identifier == c.identifier != d.identifier
    assert set(a) < set(d) and len(d) == 3
    assert set(d).isdisjoint(model.properties.ph.thermal_bridges)
    assert set(original) == {"base", "edge"}
    assert copy.rooms[0].properties.ph.ph_bldg_segment.identifier == original_segment_id(model)

    model.add_model(copy)
    restored = round_trip(model)
    assert len(restored.properties.ph.thermal_bridges) == 6
    xs = sorted(t.geometry.p1.x for t in restored.properties.ph.thermal_bridges.values())
    assert xs == [0] * 3 + [20] * 3


def original_segment_id(model):
    return model.rooms[0].properties.ph.ph_bldg_segment.identifier


def test_prefix_part_of_a_group_then_the_rest():
    model = four_rooms(overlap=True)
    model.rooms[1].add_prefix("B")
    assert len(model.properties.ph.thermal_bridges) == 5
    assert len(round_trip(model).properties.ph.thermal_bridges) == 5

    for i in (3, 0, 2):
        model.rooms[i].add_prefix("B")
    assert len(model.properties.ph.thermal_bridges) == 3


def test_prefix_is_repeatable_after_reload_and_composes():
    room = four_rooms().rooms[0]
    source = room.properties.ph.thermal_bridges
    first = room.duplicate()
    first.add_prefix("B")
    once = first.properties.ph.thermal_bridges

    second = Room.from_dict(json.loads(json.dumps(room.to_dict(abridged=False))))
    second.add_prefix("B")
    assert second.properties.ph.thermal_bridges.to_dict() == once.to_dict()

    first.add_prefix("B")
    twice = first.properties.ph.thermal_bridges
    assert first.identifier == "B_B_R0"
    assert set(twice).isdisjoint(set(source) | set(once) | set(source.prefixed("B_B")))


def test_one_prefix_on_two_moved_copies_conflicts():
    model = four_rooms()
    a, b = model.rooms[:2]
    a.add_prefix("B")
    b.move(Vector3D(10, 0, 0))
    b.add_prefix("B")

    with pytest.raises(Exception, match="share the identifier"):
        model.to_dict()


# -- Transforms ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "method,args",
    [
        ("move", (Vector3D(10, 0, 0),)),
        ("rotate", (Vector3D(0, 0, 1), 90, Point3D(1, 0, 0))),
        ("rotate_xy", (90, Point3D(1, 0, 0))),
        ("scale", (3, Point3D(1, 0, 0))),
        ("reflect", (Plane(Vector3D(1, 0, 0), Point3D(1, 0, 0)),)),
    ],
)
def test_room_transforms_keep_ids_and_leave_the_source_unchanged(method, args):
    model = four_rooms(overlap=True)
    origin = model.rooms[0].properties.ph.thermal_bridges
    target = getattr(origin["edge"], method)(*args).geometry.p2
    dest = model.duplicate()
    assert dest.rooms[0].properties.ph.thermal_bridges is origin

    getattr(dest, method)(*args)

    a, b, c, d = [r.properties.ph.thermal_bridges for r in dest.rooms]
    assert a.identifier == b.identifier == c.identifier == origin.identifier
    assert a["edge"].geometry.p2.is_equivalent(target, 1e-6)
    assert d["edge"].geometry.p2.is_equivalent(target, 1e-6)
    assert origin["edge"].geometry.p2 == Point3D(3, 0, 0)
    assert len(round_trip(dest).properties.ph.thermal_bridges) == 3


def test_units_and_a_partial_move_conflict():
    model = four_rooms()
    model.convert_to_units("Millimeters")
    assert model.rooms[0].properties.ph.thermal_bridges["edge"].length == 3000

    model.rooms[0].move(Vector3D(1, 0, 0))
    with pytest.raises(Exception, match="share the identifier"):
        model.to_dict()


# -- Last transform and last prefix (#245) -----------------------------------------------------


def test_last_transform_is_reused_for_equal_arguments_only():
    source = ThermalBridgeCollection([bridge(), bridge("base")])
    moved = source.transformed("move", Vector3D(1, 0, 0))

    assert source.transformed("move", Vector3D(1, 0, 0)) is moved  # -- Equal, not the same, vector
    other = source.transformed("move", Vector3D(0, 2, 0))
    assert other is not moved and other["edge"].geometry.p1 == Point3D(0, 2, 0)
    scaled = source.transformed("scale", 2, Point3D())
    rotated = source.transformed("rotate_xy", 2, Point3D())
    assert rotated is not scaled and rotated["edge"].geometry.p2.is_equivalent(
        Point3D(3, 0, 0).rotate_xy(0.0349066, Point3D()), 1e-6
    )
    assert source.transformed("move", Vector3D(1, 0, 0)) is not moved  # -- One entry: the last call only
    assert source["edge"].geometry.p1 == Point3D()


def test_last_prefix_is_reused_for_the_same_prefix_only():
    source = ThermalBridgeCollection([bridge(), bridge("base")])
    copied = source.prefixed("B")

    assert source.prefixed("B") is copied
    assert source.prefixed("C") is not copied and set(source.prefixed("C")).isdisjoint(copied)
    assert source.transformed("move", Vector3D(1, 0, 0)) is not copied  # -- Transform and prefix keep separate entries


def test_last_entries_stay_out_of_to_dict_deepcopy_and_pickle():
    source = ThermalBridgeCollection([bridge()])
    written = source.to_dict()
    moved = source.transformed("move", Vector3D(1, 0, 0))
    copied = source.prefixed("B")

    assert source.to_dict() == written
    for clone in (deepcopy(source), pickle.loads(pickle.dumps(source))):
        assert clone._last_transform is None and clone._last_prefix is None
        assert clone.to_dict() == written
        assert clone.transformed("move", Vector3D(1, 0, 0)) is not moved
        assert clone.prefixed("B") is not copied
        assert clone.prefixed("B").to_dict() == copied.to_dict()


def test_a_collection_pickled_before_the_last_entries_still_transforms_and_prefixes():
    source = ThermalBridgeCollection([bridge()])
    old_state = {"_items": source._items, "_identifier": source.identifier}
    restored = ThermalBridgeCollection.__new__(ThermalBridgeCollection)
    restored.__setstate__(old_state)

    assert restored.transformed("move", Vector3D(1, 0, 0))["edge"].geometry.p1 == Point3D(1, 0, 0)
    assert restored.prefixed("B").to_dict() == source.prefixed("B").to_dict()


def test_rooms_moved_together_share_one_collection_and_move_each_run_once(monkeypatch):
    calls = []
    original_move = PhThermalBridge.move
    monkeypatch.setattr(PhThermalBridge, "move", lambda self, vec: calls.append(1) or original_move(self, vec))
    model = four_rooms(overlap=True)

    dest = model.duplicate()
    dest.move(Vector3D(10, 0, 0))
    a, b, c, d = [r.properties.ph.thermal_bridges for r in dest.rooms]
    assert a is b is c and a is not d
    assert len(calls) == 2 + 3  # -- Runs per distinct collection, not HB Rooms x runs

    del calls[:]
    copies = []
    for room in model.rooms[:3]:  # -- As HB Move copies HB Rooms: duplicate, move, prefix, one at a time
        new_room = room.duplicate()
        new_room.move(Vector3D(20, 0, 0))
        new_room.add_prefix("B")
        copies.append(new_room.properties.ph.thermal_bridges)
    assert copies[0] is copies[1] is copies[2] and len(calls) == 2

    again = model.duplicate()
    again.move(Vector3D(0, 5, 0))
    assert again.rooms[0].properties.ph.thermal_bridges is not a
    assert again.rooms[0].properties.ph.thermal_bridges["edge"].geometry.p1 == Point3D(0, 5, 0)


# -- HB Room --------------------------------------------------------------------------------


def test_room_requires_a_collection_and_shares_it_on_duplicate():
    room = Room.from_box("R")
    assert not room.properties.ph.thermal_bridges
    with pytest.raises(TypeError, match="with_added"):
        room.properties.ph.thermal_bridges = [bridge()]
    room.properties.ph.thermal_bridges = ThermalBridgeCollection([bridge()])

    assert room.duplicate().properties.ph.thermal_bridges is room.properties.ph.thermal_bridges


def test_standalone_room_round_trip():
    room = four_rooms().rooms[0]
    raw = json.loads(json.dumps(room.to_dict(abridged=False)))
    ph = raw["properties"]["ph"]

    assert [d["identifier"] for d in ph["thermal_bridge_collection"]["thermal_bridges"]] == ["base", "edge"]
    assert "thermal_bridges" not in ph["ph_bldg_segment"]
    restored = Room.from_dict(raw)
    assert restored.properties.ph.thermal_bridges.to_dict() == room.properties.ph.thermal_bridges.to_dict()

    empty = Room.from_box("E").to_dict(abridged=False)["properties"]["ph"]
    assert empty["thermal_bridge_collection"] is None


def test_standalone_v1_room_reads_its_segment_runs():
    room = four_rooms().rooms[0]
    raw = room.to_dict(abridged=False)
    ph = raw["properties"]["ph"]
    ph["ph_bldg_segment"]["thermal_bridges"] = {
        d["identifier"]: d for d in ph.pop("thermal_bridge_collection")["thermal_bridges"]
    }

    restored = Room.from_dict(raw)

    assert set(restored.properties.ph.thermal_bridges) == {"base", "edge"}
    assert "thermal_bridges" not in restored.to_dict(abridged=False)["properties"]["ph"]["ph_bldg_segment"]


@pytest.mark.parametrize("kind", ["both", "reference"])
def test_invalid_standalone_room(kind):
    room = four_rooms().rooms[0]
    raw = room.to_dict(abridged=False)
    ph = raw["properties"]["ph"]
    if kind == "both":
        ph["ph_bldg_segment"]["thermal_bridges"] = {"x": bridge("x").to_dict()}
    else:
        ph["thermal_bridge_collection_id"] = room.properties.ph.thermal_bridges.identifier
    with pytest.raises(ValueError, match="Thermal Bridge"):
        Room.from_dict(raw)


# -- HB Model ---------------------------------------------------------------------------------


def test_model_writes_each_run_once_and_restores_sharing():
    model = four_rooms(overlap=True)
    data = json.loads(json.dumps(model.to_dict()))
    for _ in range(2):
        ph = data["properties"]["ph"]
        refs = [room["properties"]["ph"]["thermal_bridge_collection_id"] for room in data["rooms"]]
        assert ph["format_version"] == 2
        assert len(set(refs)) == 2 and len(ph["thermal_bridge_collections"]) == 2
        assert [d["identifier"] for d in ph["thermal_bridges"]] == ["base", "edge", "extra"]
        assert json.dumps(data).count('"psi_value"') == 3
        assert "thermal_bridges" not in ph["building_segments"][0]

        model = Model.from_dict(data)
        a, b, c, d = [r.properties.ph.thermal_bridges for r in model.rooms]
        assert a is b is c and a is not d
        assert a["base"] is d["base"]
        again = json.loads(json.dumps(model.to_dict()))
        assert again["properties"]["ph"] == ph
        data = again


def test_model_without_thermal_bridges_writes_empty_lists():
    ph = Model("Empty", [Room.from_box("R")]).to_dict()["properties"]["ph"]

    assert ph["format_version"] == 2
    assert ph["thermal_bridge_collections"] == [] and ph["thermal_bridges"] == []


def test_added_runs_after_a_gather_stay_local():
    model = four_rooms()
    props = model.rooms[-1].properties.ph
    props.thermal_bridges = props.thermal_bridges.with_added([bridge("last")])

    restored = round_trip(model)

    assert len(restored.rooms[0].properties.ph.thermal_bridges) == 2
    assert len(restored.rooms[-1].properties.ph.thermal_bridges) == 3
    assert len(restored.properties.ph.thermal_bridges) == 3


def test_external_writer_may_use_any_collection_key():
    data = four_rooms().to_dict()
    ph = data["properties"]["ph"]
    ph["thermal_bridge_collections"][0]["identifier"] = "segment-runs"
    for rm in data["rooms"]:
        rm["properties"]["ph"]["thermal_bridge_collection_id"] = "segment-runs"

    restored = Model.from_dict(data)

    assert restored.rooms[0].properties.ph.thermal_bridges.identifier != "segment-runs"
    written = restored.to_dict()["properties"]["ph"]["thermal_bridge_collections"]
    assert written == four_rooms().to_dict()["properties"]["ph"]["thermal_bridge_collections"]


@pytest.mark.parametrize(
    "kind",
    [
        "dangling_run",
        "repeated_run_in_collection",
        "duplicate_definition",
        "unused_definition",
        "empty_collection",
        "repeated_collection",
        "unused_collection",
        "missing_collection",
        "inline_room_collection",
        "segment_runs",
        "keys_without_version",
    ],
)
def test_invalid_v2_model_fails(kind):
    data = four_rooms().to_dict()
    ph = data["properties"]["ph"]
    row = ph["thermal_bridge_collections"][0]
    rooms = [rm["properties"]["ph"] for rm in data["rooms"]]
    if kind == "dangling_run":
        row["thermal_bridge_ids"][0] = "bad"
    elif kind == "repeated_run_in_collection":
        row["thermal_bridge_ids"].append(row["thermal_bridge_ids"][0])
    elif kind == "duplicate_definition":
        ph["thermal_bridges"].append(dict(ph["thermal_bridges"][0]))
    elif kind == "unused_definition":
        ph["thermal_bridges"].append(bridge("unused").to_dict())
    elif kind == "empty_collection":
        row["thermal_bridge_ids"] = []
    elif kind == "repeated_collection":
        ph["thermal_bridge_collections"].append(dict(row))
    elif kind == "unused_collection":
        ph["thermal_bridge_collections"].append({"identifier": "spare", "thermal_bridge_ids": ["edge"]})
    elif kind == "missing_collection":
        rooms[0]["thermal_bridge_collection_id"] = "bad"
    elif kind == "inline_room_collection":
        rooms[0]["thermal_bridge_collection"] = {}
    elif kind == "segment_runs":
        ph["building_segments"][0]["thermal_bridges"] = {"x": bridge("x").to_dict()}
    elif kind == "keys_without_version":
        del ph["format_version"]
        ph["bldg_segments"] = ph.pop("building_segments")
    with pytest.raises(Exception, match="Thermal Bridge"):
        Model.from_dict(data)


# -- v1 files ------------------------------------------------------------------------------------


def test_v1_model_gives_each_room_its_segment_runs():
    model = four_rooms(overlap=True)
    v1 = as_v1(model.to_dict())
    assert sorted(v1["properties"]["ph"]["bldg_segments"][0]["thermal_bridges"]) == ["base", "edge", "extra"]

    restored = Model.from_dict(v1)

    collections = [r.properties.ph.thermal_bridges for r in restored.rooms]
    assert all(c is collections[0] for c in collections)
    assert set(collections[0]) == {"base", "edge", "extra"}
    assert "thermal_bridges" not in restored.to_dict()["properties"]["ph"]["building_segments"][0]


def test_v1_segments_with_one_id_and_different_runs_conflict():
    model = four_rooms()
    v1 = as_v1(model.to_dict())
    segments = v1["properties"]["ph"]["bldg_segments"]
    other = json.loads(json.dumps(segments[0]))
    other["thermal_bridges"]["extra"] = bridge("extra").to_dict()
    segments.append(other)

    with pytest.raises(Exception, match="differ in Thermal Bridges"):
        Model.from_dict(v1)


def test_v1_runs_are_counted_once_after_a_physical_copy():
    """Seven runs load as seven, then fourteen after a prefixed copy."""
    rooms = [Room.from_box("R{}".format(i), origin=Point3D(5 * i, 0, 0)) for i in range(3)]
    segment = BldgSegment()
    for rm in rooms:
        rm.properties.ph.ph_bldg_segment = segment
    seven = ThermalBridgeCollection(bridge("run{}".format(i), i + 1) for i in range(7))
    rooms[0].properties.ph.thermal_bridges = seven
    model = Model.from_dict(as_v1(Model("V1", rooms).to_dict()))
    assert len(model.properties.ph.thermal_bridges) == 7

    copy = model.duplicate()
    copy.move(Vector3D(50, 0, 0))
    copy.add_prefix("B")
    model.add_model(copy)
    restored = round_trip(model)

    runs = restored.properties.ph.thermal_bridges
    assert len(runs) == 14
    assert sum(tb.length * tb.quantity for tb in runs.values()) == 2 * sum(range(1, 8))


# -- Review round 1 regressions --------------------------------------------------------------


def test_equivalent_runs_agree_in_any_order_after_identifier_cleaning():
    raw = bridge("a,b!")
    restored = PhThermalBridge.from_dict(json.loads(json.dumps(raw.to_dict())))

    for runs in ([raw, raw], [raw, restored], [restored, raw]):
        assert list(ThermalBridgeCollection(runs)) == ["ab"]


def test_runs_with_null_user_data_copy_move_and_prefix():
    tb_dict = bridge().to_dict()
    tb_dict["user_data"] = None
    collection = ThermalBridgeCollection([PhThermalBridge.from_dict(tb_dict)])

    assert collection["edge"].duplicate().user_data is None
    assert collection.transformed("move", Vector3D(1, 0, 0))["edge"].geometry.p1.x == 1
    assert len(collection.prefixed("B")) == 1


def test_v1_segment_copies_that_differ_only_in_omitted_defaults_agree():
    v1 = as_v1(four_rooms().to_dict())
    segments = v1["properties"]["ph"]["bldg_segments"]
    other = json.loads(json.dumps(segments[0]))
    for tb_dict in other["thermal_bridges"].values():
        del tb_dict["is_interior_pipe"]  # -- Older files omit it; it defaults to False
    segments.append(other)

    assert len(Model.from_dict(v1).properties.ph.thermal_bridges) == 2


def test_v2_room_without_its_link_key_or_segment_with_runs_fails():
    data = four_rooms().to_dict()
    del data["rooms"][1]["properties"]["ph"]["thermal_bridge_collection_id"]
    with pytest.raises(Exception, match="no 'thermal_bridge_collection_id'"):
        Model.from_dict(data)

    data = four_rooms().to_dict()
    data["properties"]["ph"]["building_segments"][0]["thermal_bridges"] = {"x": {}}
    with pytest.raises(Exception, match="Only v1 files store them on segments"):
        Model.from_dict(data)


@pytest.mark.parametrize("value", [{}, [], False, {"identifier": "x", "thermal_bridge_ids": ["edge"]}, "repeat"])
def test_malformed_standalone_collection_fails(value):
    raw = four_rooms().rooms[0].to_dict(abridged=False)
    ph = raw["properties"]["ph"]
    if value == "repeat":
        runs = ph["thermal_bridge_collection"]["thermal_bridges"]
        runs.append(runs[0])
    else:
        ph["thermal_bridge_collection"] = value

    with pytest.raises(ValueError, match="thermal_bridge_collection|repeats a run"):
        Room.from_dict(raw)


def test_identifier_cleaning_reaches_a_fixed_point():
    """99 letters, a space and a letter: cleaning truncates to a trailing space, and the next cleaning strips it."""
    raw = bridge("a" * 99 + " b")
    restored = PhThermalBridge.from_dict(json.loads(json.dumps(raw.to_dict())))

    for runs in ([raw, restored], [restored, raw]):
        collection = ThermalBridgeCollection(runs)
        assert len(collection) == 1 and raw.identifier in collection
    rooms = four_rooms().rooms
    rooms[0].properties.ph.thermal_bridges = ThermalBridgeCollection([raw])
    assert len(round_trip(Model("M", rooms)).properties.ph.thermal_bridges) == 3
