import pytest

from honeybee_ph import space

SPACE_CLASSES = [
    space.SpaceFloorSegment,
    space.SpaceFloor,
    space.SpaceVolume,
    space.Space,
]


@pytest.mark.parametrize("space_class", SPACE_CLASSES)
def test_duplicate_isolates_user_data(space_class):
    original = space_class()
    original.user_data["note"] = "original"

    duplicate = original.duplicate()

    assert duplicate.user_data == {"note": "original"}
    assert duplicate.user_data is not original.user_data

    duplicate.user_data["note"] = "mutated"
    duplicate.user_data["extra"] = 1
    assert original.user_data == {"note": "original"}


def _from_dict(space_class, source):
    if space_class is space.Space:
        return space_class.from_dict(source, None)
    return space_class.from_dict(source)


@pytest.mark.parametrize("space_class", SPACE_CLASSES)
def test_from_dict_isolates_user_data(space_class):
    source = space_class().to_dict()
    source["user_data"] = {"note": "original"}

    new_obj = _from_dict(space_class, source)

    assert new_obj.user_data == {"note": "original"}
    assert new_obj.user_data is not source["user_data"]

    new_obj.user_data["note"] = "mutated"
    new_obj.user_data["extra"] = 1
    assert source["user_data"] == {"note": "original"}


@pytest.mark.parametrize("space_class", SPACE_CLASSES)
def test_from_dict_without_user_data_gives_independent_dicts(space_class):
    source = space_class().to_dict()
    source.pop("user_data", None)

    first = _from_dict(space_class, source)
    second = _from_dict(space_class, source)

    first.user_data["note"] = "only first"
    assert second.user_data == {}
