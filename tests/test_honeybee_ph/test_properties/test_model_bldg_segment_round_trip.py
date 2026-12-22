import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import LineSegment3D, Plane, Point3D, Vector3D

import honeybee_ph._extend_honeybee_ph  # noqa: F401  (registers the '.ph' properties)
from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_ph.properties.model import ModelPhProperties
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
from honeybee_ph_standards.sourcefactors.factors import Factor
from honeybee_ph_utils.read_only import ReadOnlyError


def _model_with_shared_segment():
    """Return a 3-Room Model where Rooms 1 and 2 share one BldgSegment and Room 3 has its own."""
    shared_segment = BldgSegment()
    shared_segment.display_name = "Shared_Segment"
    shared_segment = shared_segment.as_read_only()

    other_segment = BldgSegment()
    other_segment.display_name = "Other_Segment"
    other_segment = other_segment.as_read_only()

    rooms = []
    for i, segment in enumerate([shared_segment, shared_segment, other_segment]):
        room = Room.from_box("room_{}".format(i), 5, 5, 3, origin=Point3D(i * 10, 0, 0))
        room.properties.ph.ph_bldg_segment = segment  # type: ignore
        rooms.append(room)

    return Model("test_model", rooms=rooms), shared_segment, other_segment


def test_model_to_dict_abridged_writes_the_unique_bldg_segments():
    model, _, _ = _model_with_shared_segment()

    d = model.properties.ph.to_dict(abridged=True)["ph"]  # type: ignore

    assert d["type"] == "ModelPhPropertiesAbridged"
    assert len(d["building_segments"]) == 2


def test_model_to_dict_unabridged_writes_the_unique_bldg_segments():
    model, _, _ = _model_with_shared_segment()

    d = model.properties.ph.to_dict(abridged=False)["ph"]  # type: ignore

    assert d["type"] == "ModelPhProperties"
    assert len(d["building_segments"]) == 2


def test_bldg_segments_survive_a_full_model_round_trip():
    """Every Room gets its BldgSegment back, and Rooms that shared one still share one."""
    model, shared_segment, other_segment = _model_with_shared_segment()

    new_model = Model.from_dict(model.to_dict())
    new_segments = [rm.properties.ph.ph_bldg_segment for rm in new_model.rooms]  # type: ignore

    assert [seg.identifier for seg in new_segments] == [
        shared_segment.identifier,
        shared_segment.identifier,
        other_segment.identifier,
    ]

    # -- The two Rooms that shared a segment resolve to one object, not two copies
    assert new_segments[0] is new_segments[1]
    assert new_segments[0] is not new_segments[2]


def _as_v1(data):
    """Turn a Model dict into a v1 file: no format version, so its Building Segments may repeat."""
    ph = data["properties"]["ph"]
    foundations = {d["identifier"]: d for d in ph.pop("foundations", [])}
    for key in ("format_version", "thermal_bridges", "thermal_bridge_collections"):
        ph.pop(key, None)
    ph["bldg_segments"] = ph.pop("building_segments")
    for rm in data["rooms"]:
        rm["properties"]["ph"].pop("thermal_bridge_collection_id", None)
        rm_ph = rm["properties"]["ph"]
        rm_ph["ph_foundations"] = [foundations[k] for k in rm_ph.pop("ph_foundation_ids", [])]
    return data


def test_model_duplicate_shares_the_read_only_bldg_segments_and_round_trips():
    model, shared_segment, other_segment = _model_with_shared_segment()

    dup_model = model.duplicate()
    dup_segments = [rm.properties.ph.ph_bldg_segment for rm in dup_model.rooms]  # type: ignore

    # -- Read-only, so the copies share the very same segments
    assert all(a is b for a, b in zip(dup_segments, [shared_segment, shared_segment, other_segment]))

    # -- No branch can edit it in place
    with pytest.raises(ReadOnlyError, match="duplicate"):
        dup_segments[0].is_certified = False

    # -- Editing a copy and assigning it to the group changes that group only
    edited = dup_segments[0].duplicate()
    edited.is_certified = False
    for rm in dup_model.rooms[:2]:
        rm.properties.ph.ph_bldg_segment = edited  # type: ignore
    dup_segments = [rm.properties.ph.ph_bldg_segment for rm in dup_model.rooms]  # type: ignore
    assert dup_segments[0].identifier == shared_segment.identifier
    assert dup_segments[1].is_certified is False
    assert dup_segments[2].is_certified is True
    assert shared_segment.is_certified is True
    assert all(rm.properties.ph.ph_bldg_segment is shared_segment for rm in model.rooms[:2])  # type: ignore

    # -- Full HBJSON round-trip preserves the edited segment, shared again
    restored = Model.from_dict(dup_model.to_dict())
    restored_segments = [rm.properties.ph.ph_bldg_segment for rm in restored.rooms]  # type: ignore
    assert restored_segments[0] is restored_segments[1]
    assert restored_segments[0].is_certified is False
    assert restored_segments[2].is_certified is True


@pytest.mark.parametrize(
    "transform_name,apply_transform,expected_tb_end",
    [
        (
            "move",
            lambda m: m.move(Vector3D(10, 0, 0)),
            Point3D(20, 0, 0),
        ),
        (
            "rotate",
            lambda m: m.rotate(Vector3D(0, 0, 1), 90, Point3D(0, 0, 0)),
            Point3D(0, 10, 0),
        ),
        (
            "rotate_xy",
            lambda m: m.rotate_xy(90, Point3D(0, 0, 0)),
            Point3D(0, 10, 0),
        ),
        (
            "reflect",
            lambda m: m.reflect(Plane(Vector3D(1, 0, 0), Point3D(0, 0, 0))),
            Point3D(-10, 0, 0),
        ),
        (
            "scale",
            lambda m: m.scale(2.0, Point3D(0, 0, 0)),
            Point3D(20, 0, 0),
        ),
        (
            "convert_to_units",
            lambda m: m.convert_to_units("Millimeters"),
            Point3D(10000, 0, 0),
        ),
    ],
)
def test_model_transforms_preserve_shared_bldg_segment_identity(transform_name, apply_transform, expected_tb_end):
    model, shared_segment, _ = _model_with_shared_segment()
    tb_geom = LineSegment3D.from_end_points(Point3D(0, 0, 0), Point3D(10, 0, 0))
    runs = ThermalBridgeCollection([PhThermalBridge(_identifier="tb_1", _geometry=tb_geom)])
    for rm in model.rooms[:2]:
        rm.properties.ph.thermal_bridges = runs

    apply_transform(model)
    segments = [rm.properties.ph.ph_bldg_segment for rm in model.rooms]  # type: ignore

    # -- The segment holds no geometry: every transform keeps the same read-only object
    assert segments[0] is shared_segment and segments[1] is shared_segment, transform_name
    assert segments[0] is not segments[2]

    # -- Each HB Room's Thermal Bridge geometry was transformed exactly once, keeping its identifiers
    for rm in model.rooms[:2]:
        transformed = rm.properties.ph.thermal_bridges
        assert transformed.identifier == runs.identifier
        assert transformed["tb_1"].geometry.p2.is_equivalent(expected_tb_end, 1e-6)

    with pytest.raises(ReadOnlyError):
        segments[0].is_certified = False


def test_model_duplicate_does_not_silently_overwrite_diverging_bldg_segments():
    model, shared_segment, _ = _model_with_shared_segment()
    diverging_copy = shared_segment.duplicate()
    diverging_copy.is_certified = False
    model.rooms[1].properties.ph.ph_bldg_segment = diverging_copy  # type: ignore

    dup_model = model.duplicate()
    seg_0 = dup_model.rooms[0].properties.ph.ph_bldg_segment  # type: ignore
    seg_1 = dup_model.rooms[1].properties.ph.ph_bldg_segment  # type: ignore

    assert seg_0 is not seg_1
    assert seg_0.is_certified is True
    assert seg_1.is_certified is False


def test_model_to_dict_raises_on_conflicting_bldg_segments_with_same_identifier():
    model, shared_segment, _ = _model_with_shared_segment()
    diverging_copy = shared_segment.duplicate()
    diverging_copy.is_certified = False
    model.rooms[1].properties.ph.ph_bldg_segment = diverging_copy  # type: ignore

    with pytest.raises(ValueError, match="Two different Building Segments share the identifier"):
        model.properties.ph.bldg_segments  # type: ignore

    with pytest.raises(Exception, match="Two different Building Segments share the identifier"):
        model.to_dict()


def test_model_to_dict_allows_identical_distinct_bldg_segment_copies():
    model, shared_segment, _ = _model_with_shared_segment()
    model.rooms[1].properties.ph.ph_bldg_segment = shared_segment.duplicate()  # type: ignore

    assert len(model.properties.ph.bldg_segments) == 2  # type: ignore
    assert len(model.to_dict()["properties"]["ph"]["building_segments"]) == 2

    restored = Model.from_dict(model.to_dict())
    assert restored.rooms[0].properties.ph.ph_bldg_segment is restored.rooms[1].properties.ph.ph_bldg_segment  # type: ignore


def test_load_properties_from_dict_raises_on_conflicting_duplicate_bldg_segments():
    model, _, _ = _model_with_shared_segment()
    data = model.to_dict()
    seg_dict = dict(data["properties"]["ph"]["building_segments"][0])
    seg_dict["is_certified"] = False
    data["properties"]["ph"]["building_segments"].append(seg_dict)

    with pytest.raises(ValueError, match="twice"):
        ModelPhProperties.load_properties_from_dict(data)
    with pytest.raises(ValueError, match="Two different Building Segments share the identifier"):
        ModelPhProperties.load_properties_from_dict(_as_v1(data))


def test_load_properties_from_dict_treats_legacy_none_and_true_is_certified_as_equivalent():
    model, shared_segment, _ = _model_with_shared_segment()
    data = _as_v1(model.to_dict())
    seg_entry = next(
        seg for seg in data["properties"]["ph"]["bldg_segments"] if seg["identifier"] == shared_segment.identifier
    )
    legacy_none_entry = dict(seg_entry)
    legacy_none_entry["is_certified"] = None
    data["properties"]["ph"]["bldg_segments"].append(legacy_none_entry)

    bldg_segments, _ = ModelPhProperties.load_properties_from_dict(data)
    assert bldg_segments[shared_segment.identifier].is_certified is True


def test_model_from_dict_allows_identical_duplicate_legacy_bldg_segments():
    """Identical duplicate legacy bldg_segments (generating fresh child UUIDs on load) must still load."""
    model, shared_segment, _ = _model_with_shared_segment()
    data = _as_v1(model.to_dict())

    # -- Convert the shared segment entry to legacy format with summer_hrv_bypass_mode
    seg_entry = next(
        seg for seg in data["properties"]["ph"]["bldg_segments"] if seg["identifier"] == shared_segment.identifier
    )
    summer_vent_dict = seg_entry.pop("summer_ventilation")
    seg_entry["summer_hrv_bypass_mode"] = summer_vent_dict["summer_bypass_mode"]

    # -- Duplicate the identical legacy entry in bldg_segments
    data["properties"]["ph"]["bldg_segments"].append(dict(seg_entry))

    restored = Model.from_dict(data)
    restored_segments = [rm.properties.ph.ph_bldg_segment for rm in restored.rooms]  # type: ignore
    assert restored_segments[0] is restored_segments[1]
    assert restored_segments[0].identifier == shared_segment.identifier
    assert restored_segments[0].summer_ventilation.summer_bypass_mode.value == "4-ALWAYS"


def test_model_properties_duplicate_never_changes_the_rooms_segments():
    model, shared_segment, _ = _model_with_shared_segment()
    separate_clone = shared_segment.duplicate().as_read_only()
    model.rooms[1].properties.ph.ph_bldg_segment = separate_clone  # type: ignore

    _ = model.properties.ph.duplicate()  # type: ignore
    assert model.rooms[1].properties.ph.ph_bldg_segment is separate_clone  # type: ignore
    _ = model.properties.ph.duplicate(new_host=model)  # type: ignore
    assert model.rooms[1].properties.ph.ph_bldg_segment is separate_clone  # type: ignore


def test_model_duplicate_isolates_bldg_segment_factors_and_child_user_data():
    model, shared_segment, _ = _model_with_shared_segment()
    editable = shared_segment.duplicate()
    editable.source_energy_factors.add_factor(Factor("ELECTRICITY", 2.8, "KWH/KWH"))
    editable.co2e_factors.add_factor(Factor("ELECTRICITY", 400.0, "G/KWH"))
    editable.summer_ventilation.user_data["sv_note"] = "original"
    editable.set_points.user_data["sp_note"] = "original"
    shared_segment = editable.as_read_only()
    for rm in model.rooms[:2]:
        rm.properties.ph.ph_bldg_segment = shared_segment  # type: ignore

    dup_model = model.duplicate()
    dup_seg = dup_model.rooms[0].properties.ph.ph_bldg_segment  # type: ignore

    # -- No nested value can be changed in place, on any branch
    with pytest.raises(ReadOnlyError):
        dup_seg.source_energy_factors.factors[0].value = 3.0
    with pytest.raises(ReadOnlyError):
        dup_seg.co2e_factors.factors.append(Factor("GAS", 1.0, "G/KWH"))
    with pytest.raises(ReadOnlyError):
        dup_seg.summer_ventilation.user_data["sv_note"] = "mutated"
    with pytest.raises(ReadOnlyError):
        dup_seg.set_points.user_data.update({"sp_note": "mutated"})

    # -- An edited copy, assigned to the duplicate's group, reaches both of its HB Rooms only
    edited = dup_seg.duplicate()
    edited.source_energy_factors.factors[0].value = 3.0
    edited.co2e_factors.factors[0].value = 150.0
    edited.summer_ventilation.user_data["sv_note"] = "mutated"
    edited.set_points.user_data["sp_note"] = "mutated"
    edited = edited.as_read_only()
    for rm in dup_model.rooms[:2]:
        rm.properties.ph.ph_bldg_segment = edited  # type: ignore
    dup_seg_1 = dup_model.rooms[1].properties.ph.ph_bldg_segment  # type: ignore
    assert dup_seg_1.source_energy_factors.factors[0].value == 3.0
    assert dup_seg_1.co2e_factors.factors[0].value == 150.0
    assert dup_seg_1.summer_ventilation.user_data["sv_note"] == "mutated"
    assert dup_seg_1.set_points.user_data["sp_note"] == "mutated"

    # -- The original Model's Building Segment and its builder are untouched
    for seg in (shared_segment, editable):
        assert seg.source_energy_factors.factors[0].value == 2.8
        assert seg.co2e_factors.factors[0].value == 400.0
        assert seg.summer_ventilation.user_data == {"sv_note": "original"}
        assert seg.set_points.user_data == {"sp_note": "original"}


@pytest.mark.parametrize(
    "omitted_keys",
    [
        ("source_energy_factors",),
        ("co2e_factors",),
        ("source_energy_factors", "co2e_factors"),
    ],
)
def test_model_from_dict_omitted_bldg_segment_factors(omitted_keys):
    model, shared_segment, _ = _model_with_shared_segment()
    editable = shared_segment.duplicate()
    editable.source_energy_factors.add_factor(Factor("ELECTRICITY", 2.8, "KWH/KWH"))
    editable.co2e_factors.add_factor(Factor("ELECTRICITY", 400.0, "G/KWH"))
    editable = editable.as_read_only()
    for rm in model.rooms[:2]:
        rm.properties.ph.ph_bldg_segment = editable  # type: ignore

    data = model.to_dict()
    for seg_dict in data["properties"]["ph"]["building_segments"]:
        for key in omitted_keys:
            del seg_dict[key]

    restored = Model.from_dict(data)
    seg_0 = restored.rooms[0].properties.ph.ph_bldg_segment  # type: ignore
    seg_1 = restored.rooms[1].properties.ph.ph_bldg_segment  # type: ignore
    seg_2 = restored.rooms[2].properties.ph.ph_bldg_segment  # type: ignore

    assert seg_0 is seg_1
    assert seg_0 is not seg_2

    if "source_energy_factors" in omitted_keys:
        assert seg_0.source_energy_factors.factors == []
        assert seg_0.source_energy_factors.name == "Source_Energy"
        assert seg_2.source_energy_factors.factors == []
        assert seg_2.source_energy_factors.name == "Source_Energy"
    else:
        assert seg_0.source_energy_factors.get_factor("ELECTRICITY").value == 2.8

    if "co2e_factors" in omitted_keys:
        assert seg_0.co2e_factors.factors == []
        assert seg_0.co2e_factors.name == "CO2"
        assert seg_2.co2e_factors.factors == []
        assert seg_2.co2e_factors.name == "CO2"
    else:
        assert seg_0.co2e_factors.get_factor("ELECTRICITY").value == 400.0

    assert restored.to_dict()["properties"]["ph"]["building_segments"]
