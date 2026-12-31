import pytest
from honeybee.aperture import Aperture
from honeybee.door import Door
from honeybee.face import Face
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import Face3D, Point3D

from honeybee_ph.properties.door import DoorPhProperties


def _rectangle(_x):
    # type: (float) -> Face3D
    """Return a 1m x 2m vertical rectangle in the y=8 plane, starting at x."""
    return Face3D([Point3D(_x, 8, 0.1), Point3D(_x + 1, 8, 0.1), Point3D(_x + 1, 8, 2.1), Point3D(_x, 8, 2.1)])


def _room_with(_doors, _apertures=()):
    # type: (list, tuple | list) -> Room
    room = Room.from_box("Room", 10, 8, 3)
    wall = room.faces[1]
    wall.add_doors(_doors)
    wall.add_apertures(_apertures)
    return room


def _flags(_model):
    # type: (Model) -> dict[str, bool]
    return {door.identifier: door.properties.ph.is_exterior_door for door in _model.doors}


def test_door_is_an_exterior_door_by_default():
    assert Door("Door", _rectangle(1)).properties.ph.is_exterior_door is True


@pytest.mark.parametrize("abridged", [False, True])
def test_dict_round_trip(abridged):
    p1 = DoorPhProperties(_host=None)
    p1.id_num = 12
    p1.is_exterior_door = False

    d1 = p1.to_dict(abridged=abridged)
    p2 = DoorPhProperties.from_dict(d1["ph"], p1.host)

    assert d1["ph"]["type"] == ("DoorPhPropertiesAbridged" if abridged else "DoorPhProperties")
    assert p2.is_exterior_door is False
    assert p2.to_dict(abridged=abridged) == d1


def test_from_dict_refuses_another_type():
    with pytest.raises(ValueError):
        DoorPhProperties.from_dict({"type": "AperturePhProperties"}, None)


def test_dict_without_the_flag_is_an_exterior_door():
    assert DoorPhProperties.from_dict({"type": "DoorPhProperties"}, None).is_exterior_door is True


def test_door_round_trip_alone():
    door = Door("Sleeve", _rectangle(1))
    door.properties.ph.is_exterior_door = False

    assert Door.from_dict(door.to_dict()).properties.ph.is_exterior_door is False


def test_duplicate_door_keeps_the_properties():
    door = Door("Sleeve", _rectangle(1))
    door.properties.ph.id_num = 12
    door.properties.ph.is_exterior_door = False

    duplicate = door.duplicate()

    assert duplicate.properties.ph.is_exterior_door is False
    assert duplicate.properties.ph.id_num == 12
    assert duplicate.properties.ph.host is duplicate


def test_model_round_trip_with_a_door_and_an_aperture_in_one_face():
    sleeve, aperture = Door("Sleeve", _rectangle(1)), Aperture("Window", _rectangle(4))
    sleeve.properties.ph.id_num = 12
    sleeve.properties.ph.is_exterior_door = False
    aperture.properties.ph.variant_type = "Type A"

    d1 = Model("Model", [_room_with([sleeve], [aperture])]).to_dict()
    model = Model.from_dict(d1)

    assert model.doors[0].properties.ph.is_exterior_door is False
    assert model.doors[0].properties.ph.id_num == 12
    assert model.apertures[0].properties.ph.variant_type == "Type A"
    assert model.to_dict() == d1


def test_model_round_trip_keeps_each_orphaned_doors_flag():
    in_room, in_face, alone = [Door(name, _rectangle(1)) for name in ("InRoom", "InFace", "Alone")]
    in_face.properties.ph.is_exterior_door = False
    face = Face("Wall", Face3D([Point3D(0, 8, 0), Point3D(9, 8, 0), Point3D(9, 8, 3), Point3D(0, 8, 3)]))
    face.add_door(in_face)

    d1 = Model("Model", [_room_with([in_room])], orphaned_faces=[face], orphaned_doors=[alone]).to_dict()

    assert _flags(Model.from_dict(d1)) == {"InRoom": True, "InFace": False, "Alone": True}


def test_old_model_with_doors_and_no_ph_key_loads():
    old, sleeve = Door("Old", _rectangle(1)), Door("Sleeve", _rectangle(4))
    sleeve.properties.ph.is_exterior_door = False
    d1 = Model("Model", [_room_with([old, sleeve])]).to_dict()
    old_dict = d1["rooms"][0]["faces"][1]["doors"][0]
    assert old_dict["identifier"] == "Old"
    del old_dict["properties"]["ph"]

    # -- The Door with no 'ph' takes the default and does not shift the next Door's values.
    assert _flags(Model.from_dict(d1)) == {"Old": True, "Sleeve": False}


@pytest.mark.parametrize("bad_flag", ["false", "true", 0, 1, None, [], {}])
def test_door_rejects_non_bool_is_exterior_door(bad_flag):
    with pytest.raises(ValueError, match="is_exterior_door"):
        DoorPhProperties.from_dict({"type": "DoorPhProperties", "is_exterior_door": bad_flag}, None)

    prop = DoorPhProperties(_host=None)
    prop.id_num = 5
    prop.is_exterior_door = False
    with pytest.raises(ValueError, match="is_exterior_door"):
        prop.apply_properties_from_dict({"id_num": 99, "is_exterior_door": bad_flag})

    # -- Direct apply must not partially mutate id_num before failing on is_exterior_door.
    assert prop.id_num == 5
    assert prop.is_exterior_door is False


@pytest.mark.parametrize("bad_id", [True, False, 1.5, "2", None, [], {}])
def test_door_rejects_non_int_id_num(bad_id):
    with pytest.raises(ValueError, match="id_num"):
        DoorPhProperties.from_dict({"type": "DoorPhProperties", "id_num": bad_id}, None)

    prop = DoorPhProperties(_host=None)
    prop.id_num = 5
    prop.is_exterior_door = False
    with pytest.raises(ValueError, match="id_num"):
        prop.apply_properties_from_dict({"id_num": bad_id, "is_exterior_door": True})

    assert prop.id_num == 5
    assert prop.is_exterior_door is False


@pytest.mark.parametrize("bad_dict", [None, "not-a-dict", [], 123])
def test_door_rejects_non_dict_input(bad_dict):
    with pytest.raises(ValueError):
        DoorPhProperties.from_dict(bad_dict, None)
    with pytest.raises(ValueError):
        DoorPhProperties(_host=None).apply_properties_from_dict(bad_dict)


def test_door_apply_rejects_wrong_type_and_accepts_missing_type():
    prop = DoorPhProperties(_host=None)
    prop.id_num = 3
    prop.is_exterior_door = False
    with pytest.raises(ValueError, match="DoorPhProperties"):
        prop.apply_properties_from_dict({"type": "AperturePhPropertiesAbridged", "is_exterior_door": True})
    assert prop.id_num == 3
    assert prop.is_exterior_door is False

    # -- Missing keys keep backward-compatible defaults.
    prop.apply_properties_from_dict({})
    assert prop.id_num == 0
    assert prop.is_exterior_door is True
