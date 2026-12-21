# -*- coding: utf-8 -*-
"""Shared collections v2 phase 06: each PV array is one read-only device shared by the HB Rooms it serves.

https://github.com/PH-Tools/honeybee_ph/issues/215
"""

import copy
import json

import pytest
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.read_only import ReadOnlyError
from honeybee_phhvac.properties.room import RoomPhHvacProperties
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice, distinct_renewable_devices

from ._v1_hbjson import as_v1


def _array(kwh=1000.0, name="Roof PV", identifier=None):
    array = PhPhotovoltaicDevice()
    if identifier:
        array.identifier = identifier
    array.display_name = name
    array.photovoltaic_renewable_energy = kwh
    array.array_size = 6.5
    array.utilization_factor = 0.9
    return array


def _rooms(names="ABC"):
    return [Room.from_box(name, 4, 4, 3, origin=Point3D(6 * i, 0, 0)) for i, name in enumerate(names)]


def _pv(room):
    return sorted(room.properties.ph_hvac.renewable_devices)


def _json(model):
    return json.loads(json.dumps(model.to_dict()))


def _reload(model):
    return Model.from_dict(_json(model))


def _model(*arrays_per_room):
    """One HB Room per argument, each served by the arrays given for it (shared, as Add Renewable assigns them)."""
    rooms = _rooms("ABCDEFGHIJ"[: len(arrays_per_room)])
    shared = {}
    for room, arrays in zip(rooms, arrays_per_room):
        for array in arrays:
            room.properties.ph_hvac.add_renewable_device(shared.setdefault(id(array), array.as_read_only()))
    return Model("m", rooms)


def _kwh(model):
    return sum(d.photovoltaic_renewable_energy for d in model.properties.ph_hvac.renewable_devices)


# -----------------------------------------------------------------------------
# -- Sharing and protection


def test_an_added_array_is_shared_read_only_and_the_input_stays_editable():
    array = _array()
    a, b = _rooms("AB")
    a.properties.ph_hvac.add_renewable_device(array)
    b.properties.ph_hvac.add_renewable_device(array)

    (held_a,), (held_b,) = _pv(a), _pv(b)
    assert held_a is not array and held_a.is_read_only and held_a.identifier == array.identifier
    assert held_b is not array and held_b.has_same_configuration(held_a)
    array.photovoltaic_renewable_energy = 5  # -- The caller's object stays editable and never reaches the HB Rooms
    assert held_a.photovoltaic_renewable_energy == 1000


def test_a_read_only_array_is_held_as_it_is():
    shared = _array().as_read_only()
    a, b = _rooms("AB")
    a.properties.ph_hvac.add_renewable_device(shared)
    b.properties.ph_hvac.add_renewable_device(shared)

    assert _pv(a)[0] is shared and _pv(b)[0] is shared


@pytest.mark.parametrize(
    "edit",
    [
        lambda d: setattr(d, "photovoltaic_renewable_energy", 3000),
        lambda d: setattr(d, "identifier", "other"),
        lambda d: setattr(d, "location_type", 2),
        lambda d: d.user_data.update({"k": 1}),
    ],
    ids=["energy", "identifier", "method", "user_data"],
)
def test_a_held_array_refuses_every_in_place_edit(edit):
    room = _rooms("A")[0]
    room.properties.ph_hvac.add_renewable_device(_array())

    with pytest.raises(ReadOnlyError, match="duplicate"):
        edit(_pv(room)[0])


def test_the_held_set_cannot_be_changed_directly():
    room = _rooms("A")[0]
    room.properties.ph_hvac.add_renewable_device(_array())

    with pytest.raises(AttributeError):
        room.properties.ph_hvac.renewable_devices.add(_array(identifier="sneaked-in"))


def test_duplicate_is_an_editable_copy_of_the_same_array_sharing_nothing():
    held = _array().as_read_only()
    copied = held.duplicate()

    assert not copied.is_read_only and copied.has_same_configuration(held)
    copied.user_data["note"] = "edited"
    assert "note" not in held.user_data


def test_room_and_model_copies_share_one_array():
    roof = _array()
    model = _model([roof], [roof])
    copies = [model.duplicate(), Model("m2", [r.duplicate() for r in model.rooms])]

    for copied in [model] + copies:
        first = _pv(copied.rooms[0])[0]
        assert all(_pv(r) == [first] and _pv(r)[0] is first for r in copied.rooms)
        assert _kwh(copied) == 1000


def test_deepcopy_restores_protection_and_hb_rooms_copied_together_share_one_object():
    roof = _array()
    rooms = copy.deepcopy(_model([roof], [roof]).rooms)

    assert _pv(rooms[0])[0] is _pv(rooms[1])[0]
    assert _pv(rooms[0])[0].is_read_only


def test_hvac_duplicate_carries_every_array():
    hvac = RoomPhHvacProperties(None)
    hvac.add_renewable_device(_array())
    hvac.add_renewable_device(_array(600, identifier="second"))

    assert sorted(d.identifier for d in hvac.duplicate().renewable_devices) == sorted(
        d.identifier for d in hvac.renewable_devices
    )


# -----------------------------------------------------------------------------
# -- Identity


def test_one_array_on_one_two_or_ten_hb_rooms_is_one_array():
    array = _array()
    for n in (1, 2, 10):
        model = _model(*([array] for _ in range(n)))
        assert len(model.properties.ph_hvac.renewable_devices) == 1
        assert _kwh(_reload(model)) == 1000


def test_a_second_array_on_one_hb_room_adds_its_own_energy_and_removing_it_restores_the_total():
    roof, garage = _array(1000, "Roof"), _array(600, "Garage")
    model = _model([roof], [roof, garage])
    assert _kwh(model) == 1600 and len(model.properties.ph_hvac.renewable_devices) == 2

    model.rooms[1].properties.ph_hvac.remove_renewable_device(garage)
    assert _kwh(model) == 1000
    assert _kwh(_reload(model)) == 1000


def test_removing_one_link_keeps_the_array_on_the_other_hb_rooms():
    roof = _array()
    model = _model([roof], [roof])
    model.rooms[0].properties.ph_hvac.remove_renewable_device(roof.identifier)

    assert _pv(model.rooms[0]) == [] and _kwh(model) == 1000
    with pytest.raises(KeyError, match="does not serve"):
        model.rooms[0].properties.ph_hvac.remove_renewable_device(roof)


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_equal_arrays_with_their_own_identifiers_stay_separate_in_either_order(order):
    arrays = [_array(1000, "Same name"), _array(1000, "Same name")]
    model = _model([arrays[order[0]]], [arrays[order[1]]])

    assert len(model.properties.ph_hvac.renewable_devices) == 2
    assert _kwh(_reload(model)) == 2000


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_two_different_arrays_under_one_identifier_are_refused_in_either_order(order):
    arrays = [_array(1000, identifier="pv-1"), _array(3000, identifier="pv-1")]
    model = _model([arrays[order[0]]], [arrays[order[1]]])

    with pytest.raises(ValueError, match="photovoltaic_renewable_energy") as err:
        model.properties.ph_hvac.renewable_devices
    assert "HB Room 'A'" in str(err.value) and "HB Room 'B'" in str(err.value)
    with pytest.raises(Exception, match="share the identifier 'pv-1'"):  # -- Honeybee re-raises as Exception
        model.to_dict()


def test_adding_a_different_array_under_a_held_identifier_is_refused_and_an_equal_one_is_kept():
    room = _rooms("A")[0]
    hvac = room.properties.ph_hvac
    hvac.add_renewable_device(_array(1000, identifier="pv-1"))
    held = _pv(room)[0]

    hvac.add_renewable_device(_array(1000, identifier="pv-1"))
    assert _pv(room) == [held] and _pv(room)[0] is held
    with pytest.raises(ValueError, match="photovoltaic_renewable_energy"):
        hvac.add_renewable_device(_array(3000, identifier="pv-1"))
    assert _pv(room)[0] is held


def test_none_adds_nothing_and_a_non_device_or_blank_identifier_is_refused():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_renewable_device(None)
    assert hvac.renewable_devices == frozenset()

    with pytest.raises(TypeError):
        hvac.add_renewable_device("pv")
    for blank in ("", "  ", None):
        array = _array()
        array.identifier = blank
        with pytest.raises(ValueError, match="nonblank text identifier"):
            hvac.add_renewable_device(array)


def test_distinct_arrays_keep_first_use_order():
    a, b = _array(identifier="b-first"), _array(identifier="a-second")

    assert [d.identifier for d in distinct_renewable_devices([("x", a), ("y", b), ("z", a)])] == [
        "b-first",
        "a-second",
    ]


# -----------------------------------------------------------------------------
# -- Copies of a building


def test_a_prefix_makes_a_new_array_shared_by_the_copied_hb_rooms():
    roof = _array()
    model = _model([roof], [roof])
    copied = model.duplicate()
    for room in copied.rooms:
        room.add_prefix("Bldg2")

    (new,) = copied.properties.ph_hvac.renewable_devices  # -- Each HB Room holds an equal copy until saved
    assert new.identifier != roof.identifier
    (reloaded,) = _reload(copied).properties.ph_hvac.renewable_devices
    assert reloaded.identifier == new.identifier
    assert _kwh(Model("site", model.rooms + copied.rooms)) == 2000  # -- A second installed array


def test_a_duplicated_building_without_a_prefix_keeps_the_same_array():
    roof = _array()
    model = _model([roof], [roof])
    site = Model("site", model.rooms + model.duplicate().rooms)

    assert _kwh(site) == 1000  # -- Retained credit, not a second array


def test_a_blank_prefix_keeps_the_array():
    roof = _array()
    model = _model([roof])
    model.rooms[0].add_prefix("")

    assert _pv(model.rooms[0])[0].identifier == roof.identifier


def test_transforms_and_units_keep_the_arrays():
    roof = _array()
    model = _model([roof], [roof])
    model.move(Vector3D(1, 2, 0))
    model.rotate_xy(30, Point3D(0, 0, 0))
    model.convert_to_units("Feet")

    assert [d.identifier for d in model.properties.ph_hvac.renewable_devices] == [roof.identifier]
    assert _kwh(_reload(model)) == 1000


# -----------------------------------------------------------------------------
# -- HBJSON


def _v2_data():
    roof, garage = _array(1000, "Roof"), _array(600, "Garage")
    garage.location_type = 2
    garage.offsite_utilization_type = 3
    return _json(_model([roof], [roof, garage], [])), roof, garage


def _hvac(data):
    return data["properties"]["ph_hvac"]


def _room_hvac(data, i):
    return data["rooms"][i]["properties"]["ph_hvac"]


def test_v2_writes_each_array_once_and_reloads_one_shared_object():
    data, roof, garage = _v2_data()

    assert sorted(d["identifier"] for d in _hvac(data)["renewable_devices"]) == sorted(
        [roof.identifier, garage.identifier]
    )
    assert [_room_hvac(data, i)["renewable_device_ids"] for i in range(3)] == [
        [roof.identifier],
        sorted([roof.identifier, garage.identifier]),
        [],
    ]
    assert all("renewable_devices" not in _room_hvac(data, i) for i in range(3))

    rooms = Model.from_dict(data).rooms
    by_id = dict((d.identifier, d) for d in _pv(rooms[1]))
    assert _pv(rooms[0])[0] is by_id[roof.identifier] and by_id[roof.identifier].is_read_only
    assert by_id[garage.identifier].location_type == 2 and by_id[garage.identifier].offsite_utilization_type == 3
    assert by_id[roof.identifier].location_type is None and by_id[roof.identifier].onsite_utilization_type is None
    assert isinstance(by_id[roof.identifier], PhPhotovoltaicDevice)
    assert _json(Model.from_dict(data)) == data


def _drop(key):
    def edit(data):
        del _room_hvac(data, 0)[key]

    return edit


def _set(key, value, room=0):
    def edit(data):
        _room_hvac(data, room)[key] = value

    return edit


def _twice(data):
    _hvac(data)["renewable_devices"].append(copy.deepcopy(_hvac(data)["renewable_devices"][0]))


def _unused(data):
    _room_hvac(data, 1)["renewable_device_ids"] = _room_hvac(data, 0)["renewable_device_ids"]


def _blank_definition(data):
    _hvac(data)["renewable_devices"][0]["identifier"] = 7


@pytest.mark.parametrize(
    "edit, message",
    [
        (_drop("renewable_device_ids"), r"no 'renewable_device_ids' \(use \[\] for no"),
        (_set("renewable_device_ids", "pv"), "must be a list"),
        (_set("renewable_device_ids", [7]), "must be a list of Renewable Energy Device identifiers"),
        (_set("renewable_device_ids", ["missing"]), "does not define"),
        (_set("renewable_devices", []), "must link to its Renewable Energy Device by"),
        (_unused, "No HB Room uses Renewable Energy Devices"),
        (_twice, "twice"),
        (_blank_definition, "identifier is not text"),
    ],
    ids=["missing link", "not a list", "not text", "dangling", "inline in v2", "unused", "defined twice", "bad id"],
)
def test_the_v2_reader_refuses_broken_links(edit, message):
    data = _v2_data()[0]
    edit(data)

    with pytest.raises(Exception, match=message):  # -- Honeybee re-raises as Exception
        Model.from_dict(data)


def test_an_hb_room_listing_one_array_twice_is_refused():
    data = _v2_data()[0]
    links = _room_hvac(data, 0)["renewable_device_ids"]
    links.append(links[0])

    with pytest.raises(Exception, match="lists the same Renewable Energy Device twice"):
        Model.from_dict(data)


def test_a_link_whose_model_extension_is_missing_is_refused():
    data = _v2_data()[0]
    del data["properties"]["ph_hvac"]
    for i in range(3):
        for other in ("ventilation_system_id", "hot_water_system_id"):
            del _room_hvac(data, i)[other]

    with pytest.raises(Exception, match="by 'renewable_device_ids'"):
        Model.from_dict(data)


def test_a_standalone_hb_room_embeds_its_arrays_and_refuses_a_detached_link():
    room = _model([_array()]).rooms[0]
    room_dict = room.to_dict()
    embedded = room_dict["properties"]["ph_hvac"]["renewable_devices"]

    assert [d["photovoltaic_renewable_energy"] for d in embedded] == [1000]
    assert _pv(Room.from_dict(room_dict))[0].has_same_configuration(_pv(room)[0])

    hvac_dict = room.properties.ph_hvac.to_dict(abridged=True)["ph_hvac"]
    for other in ("ventilation_system_id", "hot_water_system_id", "supportive_device_ids", "exhaust_vent_device_ids"):
        del hvac_dict[other]
    with pytest.raises(ValueError, match="Renewable Energy Device reference needs its HB Model"):
        RoomPhHvacProperties.from_dict(hvac_dict, None)


def test_a_room_dict_naming_an_array_that_is_not_given_is_refused():
    hvac_dict = _model([_array(identifier="pv-1")]).rooms[0].properties.ph_hvac.to_dict(abridged=True)["ph_hvac"]

    with pytest.raises(ValueError, match="'pv-1', which is not given"):
        RoomPhHvacProperties(None).apply_properties_from_dict(hvac_dict, {"renewable_devices": {}})


def test_v1_embedded_copies_load_as_one_shared_array():
    data = as_v1(_v2_data()[0])
    assert "renewable_devices" in _room_hvac(data, 0) and "renewable_devices" not in _hvac(data)

    rooms = Model.from_dict(data).rooms
    roof_a = _pv(rooms[0])[0]
    assert any(d is roof_a for d in _pv(rooms[1])) and roof_a.is_read_only
    assert sum(d.photovoltaic_renewable_energy for d in Model("m", rooms).properties.ph_hvac.renewable_devices) == 1600


def test_v1_conflicting_copies_under_one_identifier_are_refused():
    data = as_v1(_v2_data()[0])
    roof_on_b = [d for d in _room_hvac(data, 1)["renewable_devices"] if d["photovoltaic_renewable_energy"] == 1000][0]
    roof_on_b["photovoltaic_renewable_energy"] = 3000

    with pytest.raises(Exception, match="photovoltaic_renewable_energy"):
        Model.from_dict(data)


def test_v1_and_v2_markers_must_not_mix():
    data = as_v1(_v2_data()[0])
    _room_hvac(data, 0)["renewable_device_ids"] = []
    with pytest.raises(Exception, match="links but no 'registry_version'"):
        Model.from_dict(data)

    data = as_v1(_v2_data()[0])
    _hvac(data)["renewable_devices"] = []
    with pytest.raises(Exception, match="Model Renewable Energy Devices but no 'registry_version'"):
        Model.from_dict(data)


def test_a_registry_2_file_written_before_pv_moved_still_reads_embedded_arrays():
    data, roof, _ = _v2_data()
    definitions = dict((d["identifier"], d) for d in _hvac(data).pop("renewable_devices"))
    for i in range(3):
        rm_hvac = _room_hvac(data, i)
        rm_hvac["renewable_devices"] = [copy.deepcopy(definitions[k]) for k in rm_hvac.pop("renewable_device_ids")]

    rooms = Model.from_dict(data).rooms
    assert _pv(rooms[0])[0].identifier == roof.identifier
    assert any(d is _pv(rooms[0])[0] for d in _pv(rooms[1]))


# -----------------------------------------------------------------------------
# -- Review round 1


def test_changing_the_held_set_names_the_methods_to_use():
    room = _rooms("A")[0]
    room.properties.ph_hvac.add_renewable_device(_array())

    for change in ("add", "remove", "discard"):
        with pytest.raises(ReadOnlyError, match="add_renewable_device"):
            getattr(room.properties.ph_hvac.renewable_devices, change)(_array())
    with pytest.raises(ReadOnlyError, match="remove_renewable_device"):
        room.properties.ph_hvac.renewable_devices.clear()


def test_a_deep_copied_array_edited_before_first_use_keeps_its_link_in_step():
    model = _model([_array(identifier="a")])
    copied_model, copied_array = copy.deepcopy((model, _pv(model.rooms[0])[0]))
    copied_array.identifier = "b"  # -- Still editable: the copied HB Room has not protected it yet

    data = _json(copied_model)
    assert _room_hvac(data, 0)["renewable_device_ids"] == ["b"]
    assert [d.identifier for d in Model.from_dict(data).properties.ph_hvac.renewable_devices] == ["b"]


def test_a_prefix_that_fails_leaves_the_arrays_in_place():
    from honeybee_phhvac.renewable_devices import PhRenewableEnergyDevice

    room = _rooms("A")[0]
    room.properties.ph_hvac.add_renewable_device(_array(identifier="pv"))
    base = PhRenewableEnergyDevice()
    base.identifier = "base"
    room.properties.ph_hvac.add_renewable_device(base.as_read_only())

    with pytest.raises(NotImplementedError):
        room.properties.ph_hvac.add_prefix("B")
    assert sorted(d.identifier for d in room.properties.ph_hvac.renewable_devices) == ["base", "pv"]


def test_remove_refuses_another_kind_of_object_with_the_same_identifier():
    from honeybee_phhvac.hot_water_system import PhHotWaterSystem

    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_renewable_device(_array(identifier="p"))
    other = PhHotWaterSystem()
    other.identifier = "p"

    with pytest.raises(TypeError, match="Renewable Energy Device or its identifier"):
        hvac.remove_renewable_device(other)
    assert len(hvac.renewable_devices) == 1


@pytest.mark.parametrize(
    "ids, given",
    [("pv", {"p": None, "v": None}), (["p", "p"], {"p": None}), (["x"], {"x": None})],
    ids=["a string", "repeated", "given as None"],
)
def test_a_direct_room_load_checks_its_links_like_the_model_reader(ids, given):
    given = dict((k, _array(identifier=k)) if v is None and k != "x" else (k, v) for k, v in given.items())
    hvac_dict = {"id_num": 0, "renewable_device_ids": ids}

    with pytest.raises(ValueError):
        RoomPhHvacProperties(None).apply_properties_from_dict(hvac_dict, {"renewable_devices": given})


def test_applying_a_room_dict_replaces_the_arrays_it_had():
    hvac = _rooms("A")[0].properties.ph_hvac
    hvac.add_renewable_device(_array(identifier="p"))
    q = _array(identifier="q")

    hvac.apply_properties_from_dict({"id_num": 0, "renewable_device_ids": ["q"]}, {"renewable_devices": {"q": q}})
    assert [d.identifier for d in hvac.renewable_devices] == ["q"]
    hvac.apply_properties_from_dict({"id_num": 0, "renewable_device_ids": []}, {})
    assert hvac.renewable_devices == frozenset()


def test_hb_rooms_sharing_a_renamed_deep_copy_all_follow_its_identifier():
    roof = _array(identifier="a").as_read_only()
    model = Model("m", _rooms("AB"))
    for room in model.rooms:
        room.properties.ph_hvac.add_renewable_device(roof)
    copied_model, copied_array = copy.deepcopy((model, roof))
    copied_array.identifier = "b"
    first, second = [r.properties.ph_hvac for r in copied_model.rooms]
    first.renewable_devices  # -- Protects the shared copy before the second HB Room looks

    second.remove_renewable_device("b")
    assert second.renewable_devices == frozenset()
    with pytest.raises(KeyError):
        first.remove_renewable_device("a")
    first.add_renewable_device(_array(identifier="a"))
    assert sorted(d.identifier for d in first.renewable_devices) == ["a", "b"]


def test_a_v1_hb_room_embedding_two_equal_copies_of_one_array_loads_it_once():
    data = as_v1(_v2_data()[0])
    embedded = _room_hvac(data, 0)["renewable_devices"]
    embedded.append(copy.deepcopy(embedded[0]))

    rooms = Model.from_dict(data).rooms
    assert len(rooms[0].properties.ph_hvac.renewable_devices) == 1


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_a_deep_copy_renamed_onto_another_held_array_is_refused_not_dropped(order):
    arrays = [_array(1000, identifier="a").as_read_only(), _array(3000, identifier="b").as_read_only()]
    room = _rooms("A")[0]
    for i in order:
        room.properties.ph_hvac.add_renewable_device(arrays[i])
    copied_room, copied_a = copy.deepcopy((room, arrays[0]))
    copied_a.identifier = "b"

    with pytest.raises(ValueError, match="photovoltaic_renewable_energy"):
        copied_room.properties.ph_hvac.renewable_devices
