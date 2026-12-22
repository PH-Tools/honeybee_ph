"""Foundations shared between HB Rooms: read-only ground interfaces, sparse links and the HBJSON format."""

import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import Plane, Point3D, Vector3D

from honeybee_ph import foundations
from honeybee_ph.foundations import distinct_foundations, foundations_for_rooms
from honeybee_ph_utils.read_only import ReadOnlyError, is_read_only


def _room(name, x=0.0):
    return Room.from_box(name, 3, 3, 3, origin=Point3D(x, 0, 0))


def _slab(identifier="slab", area=100.0):
    slab = foundations.PhSlabOnGrade()
    slab.identifier = identifier
    slab.display_name = "Slab {}".format(identifier)
    slab.floor_slab_area_m2 = area
    slab.floor_slab_exposed_perimeter_m = 40.0
    slab.floor_slab_u_value = 0.12
    slab.user_data = {"notes": ["poured"], "nested": {"k": [1]}}
    return slab


def _reload(model):
    return Model.from_dict(json.loads(json.dumps(model.to_dict())))


def _all_zero(cls):
    """A Foundation of cls whose every numeric field is 0.0, so zero cannot be mistaken for absence."""
    foundation = cls()
    foundation.identifier = "zero_{}".format(cls.__name__)
    for key, value in vars(foundation).items():
        if isinstance(value, float) or (key == "floor_slab_u_value"):
            setattr(foundation, key, 0.0)
    return foundation


def _authored(cls):
    """A Foundation of cls whose every numeric field holds its own non-default value."""
    foundation = cls()
    foundation.identifier = "authored_{}".format(cls.__name__)
    for i, (key, value) in enumerate(sorted(vars(foundation).items())):
        if isinstance(value, float) or (key == "floor_slab_u_value"):
            setattr(foundation, key, 10.25 + i)
    if isinstance(foundation, foundations.PhSlabOnGrade):
        foundation.perim_insulation_position = "2-HORIZONTAL"
    return foundation


SUBTYPES = [
    foundations.PhFoundation,
    foundations.PhHeatedBasement,
    foundations.PhUnheatedBasement,
    foundations.PhSlabOnGrade,
    foundations.PhVentedCrawlspace,
]


# ---------------------------------------------------------------------------------------------------------------------
# -- Protection


def test_a_rooms_foundation_is_read_only_down_to_its_user_data():
    room = _room("A")
    room.properties.ph.add_foundation(_slab())
    held = room.properties.ph.ph_foundations[0]

    assert held.is_read_only and is_read_only(held.user_data) and is_read_only(held.user_data["nested"]["k"])
    with pytest.raises(ReadOnlyError, match="duplicate"):
        held.floor_slab_area_m2 = 1.0
    with pytest.raises(ReadOnlyError, match="duplicate"):
        held.foundation_type.value = "1-HEATED_BASEMENT"
    with pytest.raises(ReadOnlyError, match="duplicate"):
        held.user_data["nested"]["k"].append(2)
    with pytest.raises(ReadOnlyError, match="add_foundation"):
        room.properties.ph.ph_foundations.append(_slab("other"))


def test_attaching_a_foundation_never_freezes_or_reaches_the_callers_object():
    slab = _slab()
    room = _room("A")
    room.properties.ph.add_foundation(slab)

    assert not slab.is_read_only and not is_read_only(slab.user_data)
    slab.floor_slab_area_m2 = 1.0
    slab.user_data["notes"].append("edited")
    held = room.properties.ph.ph_foundations[0]
    assert held.floor_slab_area_m2 == 100.0 and held.user_data["notes"] == ["poured"]


def test_duplicate_gives_an_editable_copy_of_the_same_ground_interface():
    room = _room("A")
    room.properties.ph.add_foundation(_slab())
    edited = room.properties.ph.ph_foundations[0].duplicate()

    edited.floor_slab_area_m2 = 120.0
    edited.user_data["notes"].append("edited")
    assert edited.identifier == "slab" and not edited.is_read_only
    assert room.properties.ph.ph_foundations[0].floor_slab_area_m2 == 100.0

    room.properties.ph.remove_foundation("slab")
    room.properties.ph.add_foundation(edited)
    assert room.properties.ph.ph_foundations[0].floor_slab_area_m2 == 120.0


def test_copies_of_an_hb_room_share_its_foundations_and_leave_the_input_unchanged():
    source = _room("A")
    source.properties.ph.add_foundation(_slab())
    copy = source.duplicate()
    copy.properties.ph.add_foundation(_slab("crawl"))

    assert copy.properties.ph.ph_foundations[0] is source.properties.ph.ph_foundations[0]
    assert [f.identifier for f in source.properties.ph.ph_foundations] == ["slab"]


def test_a_deep_copied_hb_room_restores_protection_before_sharing_its_foundations():
    import copy

    room = _room("A")
    room.properties.ph.add_foundation(_slab())
    copied = copy.deepcopy(room)
    one, two = copied.duplicate(), copied.duplicate()

    held = one.properties.ph.ph_foundations[0]
    assert held.is_read_only and held is two.properties.ph.ph_foundations[0]
    with pytest.raises(ReadOnlyError):
        held.floor_slab_area_m2 = 9.0


def test_a_conflict_names_the_differing_fields_and_both_hb_rooms():
    a, b = _room("A"), _room("B", 4.0)
    a.properties.ph.add_foundation(_slab(area=100.0))
    b.properties.ph.add_foundation(_slab(area=90.0))
    with pytest.raises(ValueError, match=r"\(A\).*\(B\).*differ in: floor_slab_area_m2\)"):
        foundations_for_rooms([a, b])


def test_older_direct_callers_of_the_room_dict_reader_add_embedded_foundations():
    room = _room("A")
    room.properties.ph.add_foundation(_slab("held"))
    room.properties.ph.apply_properties_from_dict({"ph_foundations": [_slab().to_dict()]})
    assert [f.identifier for f in room.properties.ph.ph_foundations] == ["held", "slab"]
    with pytest.raises(ValueError, match="share the identifier"):
        room.properties.ph.apply_properties_from_dict({"ph_foundations": [_slab(area=1.0).to_dict()]})


def test_a_deep_copied_model_keeps_one_shared_foundation_and_segment():
    import copy

    a, b = _room("A"), _room("B", 4.0)
    for rm in (a, b):
        rm.properties.ph.add_foundation(
            a.properties.ph.ph_foundations[0] if a.properties.ph.ph_foundations else _slab()
        )
        rm.properties.ph.ph_bldg_segment = a.properties.ph.ph_bldg_segment
    copied = copy.deepcopy(Model("m", [a, b]))
    ca, cb = (rm.properties.ph for rm in copied.rooms)

    assert ca.ph_foundations[0] is cb.ph_foundations[0] and ca.ph_foundations[0].is_read_only
    assert ca.ph_bldg_segment is cb.ph_bldg_segment and ca.ph_bldg_segment.is_read_only
    assert ca.ph_foundations[0] is not a.properties.ph.ph_foundations[0]


@pytest.mark.parametrize("identifier", ["", "   ", None])
def test_a_foundation_without_an_identifier_is_refused_before_it_is_attached(identifier):
    room = _room("A")
    slab = _slab()
    slab.identifier = identifier
    with pytest.raises(ValueError, match="no identifier"):
        room.properties.ph.add_foundation(slab)
    with pytest.raises(TypeError, match="PhFoundation"):
        room.properties.ph.add_foundation({"identifier": "slab"})
    assert room.properties.ph.ph_foundations == []


def test_add_and_remove():
    ph = _room("A").properties.ph
    ph.add_foundation(None)
    ph.add_foundation(_slab())
    ph.add_foundation(_slab())  # -- Equal: kept once
    assert [f.identifier for f in ph.ph_foundations] == ["slab"]

    with pytest.raises(ValueError, match="share the identifier 'slab'"):
        ph.add_foundation(_slab(area=50.0))
    with pytest.raises(ValueError, match="share the identifier 'slab'"):
        ph.ph_foundations = [_slab(), _slab(area=50.0)]
    assert ph.ph_foundations[0].floor_slab_area_m2 == 100.0

    with pytest.raises(KeyError, match="no Foundation 'crawl'"):
        ph.remove_foundation("crawl")
    ph.remove_foundation("slab")
    assert ph.ph_foundations == []


# ---------------------------------------------------------------------------------------------------------------------
# -- One ground interface, counted once


def test_one_slab_on_one_or_two_hb_rooms_is_one_interface_until_its_last_carrier_goes():
    a, b, c = _room("A"), _room("B", 4.0), _room("C", 8.0)
    a.properties.ph.add_foundation(_slab())
    model = Model("m", [a, b, c])
    assert [f.identifier for f in model.properties.ph.foundations] == ["slab"]

    b.properties.ph.add_foundation(a.properties.ph.ph_foundations[0])
    assert [f.identifier for f in model.properties.ph.foundations] == ["slab"]

    for loaded in (_reload(model), _reload(_reload(model))):
        ra, rb, rc = loaded.rooms
        assert ra.properties.ph.ph_foundations[0] is rb.properties.ph.ph_foundations[0]
        assert rc.properties.ph.ph_foundations == []  # -- Links are restored, never broadcast

    a.properties.ph.remove_foundation("slab")
    assert [f.identifier for f in model.properties.ph.foundations] == ["slab"]
    b.properties.ph.remove_foundation("slab")
    assert model.properties.ph.foundations == []
    assert _reload(model).to_dict()["properties"]["ph"]["foundations"] == []


def test_two_identical_slabs_with_their_own_identifiers_stay_two():
    a, b = _room("A"), _room("B", 4.0)
    a.properties.ph.add_foundation(_slab("slab_1"))
    b.properties.ph.add_foundation(_slab("slab_2"))
    model = Model("m", [a, b])

    assert [f.identifier for f in _reload(model).properties.ph.foundations] == ["slab_1", "slab_2"]


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_different_foundations_under_one_identifier_are_refused_in_either_order(order):
    rooms = [_room("A"), _room("B", 4.0)]
    rooms[order[0]].properties.ph.add_foundation(_slab(area=100.0))
    rooms[order[1]].properties.ph.add_foundation(_slab(area=90.0))
    model = Model("m", rooms)

    for operation in (lambda: model.properties.ph.foundations, model.to_dict, lambda: foundations_for_rooms(rooms)):
        with pytest.raises(Exception, match="Two different Foundations share the identifier 'slab'"):
            operation()


def test_user_data_and_display_name_are_part_of_a_foundations_configuration():
    renamed, noted = _slab(), _slab()
    renamed.display_name = "Other"
    noted.user_data["notes"] = []
    for other in (renamed, noted):
        with pytest.raises(ValueError, match="share the identifier"):
            distinct_foundations([("a", [_slab()]), ("b", [other])])


# ---------------------------------------------------------------------------------------------------------------------
# -- Values: zero, every subtype field, copies, transforms, units and both serialization paths


def _dict_of(foundation):
    return foundation.to_dict()


@pytest.mark.parametrize("cls", SUBTYPES)
@pytest.mark.parametrize("make", [lambda c: c(), _all_zero, _authored], ids=["defaults", "zero", "authored"])
def test_every_field_and_zero_survive_copies_transforms_units_and_hbjson(cls, make):
    foundation = make(cls)
    foundation.identifier = "f"
    expected = _dict_of(foundation)
    room = _room("A", 2.0)
    room.properties.ph.add_foundation(foundation)
    held = room.properties.ph.ph_foundations[0]

    room = room.duplicate()
    room.move(Vector3D(10, 5, 0))
    room.rotate(Vector3D(0, 0, 1), 30, Point3D(1, 1, 0))
    room.rotate_xy(15, Point3D(0, 0, 0))
    room.reflect(Plane(Vector3D(1, 0, 0), Point3D(3, 0, 0)))
    room.scale(2.0, Point3D(1, 0, 0))
    room.add_prefix("B")
    assert room.properties.ph.ph_foundations[0] is held

    model = Model("m", [room], units="Meters")
    model.convert_to_units("Feet")
    model.convert_to_units("Meters")
    assert model.rooms[0].properties.ph.ph_foundations[0] is held

    standalone = Room.from_dict(json.loads(json.dumps(model.rooms[0].to_dict())))
    assert _dict_of(standalone.properties.ph.ph_foundations[0]) == expected
    loaded = _reload(_reload(model))
    assert type(loaded.rooms[0].properties.ph.ph_foundations[0]) is cls
    assert _dict_of(loaded.rooms[0].properties.ph.ph_foundations[0]) == expected


# ---------------------------------------------------------------------------------------------------------------------
# -- HBJSON


def _model_dict():
    a, b, c = _room("A"), _room("B", 4.0), _room("C", 8.0)
    slab, crawl = _slab(), _slab("crawl")
    a.properties.ph.ph_foundations = [slab, crawl]
    b.properties.ph.add_foundation(slab)
    return json.loads(json.dumps(Model("m", [a, b, c]).to_dict()))


def test_v2_writes_each_foundation_once_and_links_each_hb_room():
    data = _model_dict()
    ph = data["properties"]["ph"]
    assert [f["identifier"] for f in ph["foundations"]] == ["slab", "crawl"]
    assert [rm["properties"]["ph"]["ph_foundation_ids"] for rm in data["rooms"]] == [["slab", "crawl"], ["slab"], []]
    assert not any("ph_foundations" in rm["properties"]["ph"] for rm in data["rooms"])

    loaded = Model.from_dict(data)
    assert loaded.rooms[0].properties.ph.ph_foundations[0] is loaded.rooms[1].properties.ph.ph_foundations[0]
    assert loaded.rooms[0].properties.ph.ph_foundations[0].is_read_only


def _as_v1(data):
    """Rewrite a v2 Model dict the way Honeybee-PH 1.x stored Foundations: a full copy on each HB Room."""
    ph = data["properties"]["ph"]
    definitions = {d["identifier"]: d for d in ph.pop("foundations")}
    for key in ("format_version", "thermal_bridges", "thermal_bridge_collections"):
        ph.pop(key)
    ph["bldg_segments"] = ph.pop("building_segments")
    for rm in data["rooms"]:
        rm_ph = rm["properties"]["ph"]
        rm_ph.pop("thermal_bridge_collection_id")
        rm_ph["ph_foundations"] = [dict(definitions[k]) for k in rm_ph.pop("ph_foundation_ids")]
    return data


def test_v1_embedded_copies_load_as_one_shared_foundation_per_identifier():
    data = _as_v1(_model_dict())
    # -- A v1 copy written before 'interior_wall_to_heated_*' existed is the same Foundation.
    old_copy = data["rooms"][1]["properties"]["ph"]["ph_foundations"][0]
    del old_copy["interior_wall_to_heated_area_m2"], old_copy["interior_wall_to_heated_u_value"]

    loaded = Model.from_dict(data)
    a, b, c = (rm.properties.ph.ph_foundations for rm in loaded.rooms)
    assert [f.identifier for f in a] == ["slab", "crawl"] and a[0] is b[0] and c == []
    assert loaded.to_dict()["properties"]["ph"]["format_version"] == 2

    del data["rooms"][1]["properties"]["ph"]["ph_foundations"]  # -- Before v1.10.0
    assert Model.from_dict(data).rooms[1].properties.ph.ph_foundations == []


def test_v1_copies_that_differ_under_one_identifier_are_refused():
    data = _as_v1(_model_dict())
    data["rooms"][1]["properties"]["ph"]["ph_foundations"][0]["floor_slab_area_m2"] = 1.0
    with pytest.raises(Exception, match="Two different Foundations share the identifier 'slab'"):
        Model.from_dict(data)


def _break(data, kind):
    ph = data["properties"]["ph"]
    rooms = [rm["properties"]["ph"] for rm in data["rooms"]]
    if kind == "missing_link_key":
        del rooms[2]["ph_foundation_ids"]
    elif kind == "embedded_on_abridged_room":
        rooms[2]["ph_foundations"] = []
    elif kind == "unknown_link":
        rooms[2]["ph_foundation_ids"] = ["lost"]
    elif kind == "link_text":
        rooms[1]["ph_foundation_ids"] = "slab"
    elif kind == "link_dict":
        rooms[1]["ph_foundation_ids"] = {"slab": False}
    elif kind == "repeated_link":
        rooms[1]["ph_foundation_ids"] = ["slab", "slab"]
    elif kind == "repeated_definition":
        ph["foundations"].append(dict(ph["foundations"][0]))
    elif kind == "numeric_definition_identifier":
        ph["foundations"][1]["identifier"] = 7
        rooms[0]["ph_foundation_ids"] = ["slab", "7"]
    elif kind == "definition_without_identifier":
        del ph["foundations"][1]["identifier"]
    elif kind == "unused_definition":
        rooms[0]["ph_foundation_ids"] = ["slab"]
    elif kind == "definitions_without_version":
        _as_v1(data)
        ph["foundations"] = []
    elif kind == "links_without_version":
        _as_v1(data)
        rooms[2]["ph_foundation_ids"] = []


@pytest.mark.parametrize(
    "kind",
    [
        "missing_link_key",
        "embedded_on_abridged_room",
        "unknown_link",
        "link_text",
        "link_dict",
        "repeated_link",
        "repeated_definition",
        "definition_without_identifier",
        "numeric_definition_identifier",
        "unused_definition",
        "definitions_without_version",
        "links_without_version",
    ],
)
def test_a_broken_foundation_registry_is_refused(kind):
    data = _model_dict()
    _break(data, kind)
    with pytest.raises(Exception, match="Foundation"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_foundations_and_refuses_a_bare_link():
    room = _room("A")
    room.properties.ph.add_foundation(_slab())
    room_dict = json.loads(json.dumps(room.to_dict()))
    assert room_dict["properties"]["ph"]["ph_foundations"][0]["identifier"] == "slab"
    assert Room.from_dict(room_dict).properties.ph.ph_foundations[0].is_read_only

    room_dict["properties"]["ph"]["ph_foundation_ids"] = ["slab"]
    with pytest.raises(Exception, match="needs its HB Model"):
        Room.from_dict(room_dict)


@pytest.mark.parametrize("cls", SUBTYPES)
def test_an_editable_duplicate_shares_no_nested_user_data(cls):
    source = cls()
    source.user_data = {"notes": ["a"]}
    copy_ = source.duplicate()
    copy_.user_data["notes"].append("b")
    assert source.user_data == {"notes": ["a"]}
