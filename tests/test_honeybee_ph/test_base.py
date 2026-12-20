import pytest

from honeybee_ph._base import _Base


def test_identifier_unique():
    o1 = _Base()
    o2 = _Base()

    assert o1.identifier != o2.identifier
    assert o1.identifier_short != o2.identifier_short

    assert o1.identifier_short in str(o1)
    assert o1.identifier_short in o1.ToString()
    assert o1.identifier_short in repr(o1)


def test_no_name_is_identifier():
    o1 = _Base()

    assert o1.identifier == o1.display_name


def test_display_name():
    o1 = _Base()

    assert o1.identifier == o1.display_name

    o1.display_name = "a test name"

    assert o1.identifier != o1.display_name


def test_set_attrs_from_source():
    o1 = _Base()
    o1.display_name = "A Test"
    o1.user_data["test_key"] = "test_vale"

    o2 = _Base()
    o2.set_base_attrs_from_source(o1)

    assert o1.identifier == o2.identifier
    assert o1.identifier_short == o2.identifier_short
    assert o1.display_name == o2.display_name
    assert o1.user_data == o2.user_data


@pytest.mark.parametrize(
    "raw_dict",
    [
        {},
        {"identifier": None, "display_name": None, "user_data": None},
    ],
)
def test_set_base_attrs_from_dict_missing_or_none_preserves_uuid_and_defaults(raw_dict):
    obj = _Base()
    original_id = obj.identifier

    returned = obj.set_base_attrs_from_dict(raw_dict)

    assert returned is obj
    assert obj.identifier == original_id
    assert obj.identifier != "None"
    assert obj.display_name == original_id
    assert obj.user_data == {}


def test_set_base_attrs_from_dict_display_name_tracks_restored_identifier():
    for raw_dict in ({"identifier": "custom-id"}, {"identifier": "custom-id", "display_name": None}):
        obj = _Base()
        obj.set_base_attrs_from_dict(raw_dict)
        assert obj.identifier == "custom-id"
        assert obj.display_name == "custom-id"


def test_set_base_attrs_from_dict_preserves_explicit_empty_strings():
    obj = _Base()
    obj.set_base_attrs_from_dict({"identifier": "", "display_name": ""})
    assert obj.identifier == ""
    assert obj.display_name == ""

    obj2 = _Base()
    obj2.set_base_attrs_from_dict({"identifier": "id-1", "display_name": ""})
    assert obj2.identifier == "id-1"
    assert obj2.display_name == ""


def test_set_base_attrs_from_dict_custom_default_and_custom_key():
    obj = _Base()
    obj.display_name = "Custom_Default"

    obj.set_base_attrs_from_dict({"identifier": "id-1", "name": None}, display_name_key="name")
    assert obj.identifier == "id-1"
    assert obj.display_name == "Custom_Default"

    obj.set_base_attrs_from_dict({"identifier": "id-2"}, display_name_key="name")
    assert obj.identifier == "id-2"
    assert obj.display_name == "Custom_Default"

    obj.set_base_attrs_from_dict({"identifier": "id-3", "name": ""}, display_name_key="name")
    assert obj.identifier == "id-3"
    assert obj.display_name == ""

    obj.set_base_attrs_from_dict({"identifier": "id-4", "name": "Tower A"}, display_name_key="name")
    assert obj.identifier == "id-4"
    assert obj.display_name == "Tower A"


def test_set_base_attrs_from_dict_skips_display_name_when_key_is_none():
    class _ReadOnlyDisplayName(_Base):
        @property
        def display_name(self):
            return "computed"

    obj = _ReadOnlyDisplayName()
    obj.set_base_attrs_from_dict(
        {"identifier": "ro-id", "display_name": "ignored", "user_data": {"a": 1}},
        display_name_key=None,
    )
    assert obj.identifier == "ro-id"
    assert obj.display_name == "computed"
    assert obj.user_data == {"a": 1}


def test_set_base_attrs_from_dict_shallow_copies_user_data_and_rejects_non_dict():
    nested = [1, 2]
    source_user_data = {"k": "v", "nested": nested}
    obj = _Base()
    obj.set_base_attrs_from_dict({"user_data": source_user_data})

    assert obj.user_data == {"k": "v", "nested": [1, 2]}
    assert obj.user_data is not source_user_data
    assert obj.user_data["nested"] is nested
    source_user_data["k"] = "mutated"
    assert obj.user_data["k"] == "v"

    for bad_user_data in ("not-a-dict", ["a"], 42):
        target = _Base()
        original_id = target.identifier
        target.user_data["keep"] = True
        with pytest.raises(ValueError):
            target.set_base_attrs_from_dict({"identifier": "should-not-stick", "user_data": bad_user_data})
        assert target.identifier == original_id
        assert target.display_name == original_id
        assert target.user_data == {"keep": True}

    retry_target = _Base()
    with pytest.raises(ValueError):
        retry_target.set_base_attrs_from_dict({"identifier": "retry-id", "user_data": []})
    retry_target.set_base_attrs_from_dict({"identifier": "retry-id", "user_data": {}})
    assert retry_target.identifier == "retry-id"
    assert retry_target.display_name == "retry-id"
    assert retry_target.user_data == {}
