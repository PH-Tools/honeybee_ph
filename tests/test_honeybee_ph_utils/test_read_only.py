import json
from copy import copy, deepcopy

import pytest

from honeybee_ph_utils.read_only import (
    Freezable,
    ReadOnlyDict,
    ReadOnlyError,
    ReadOnlyList,
    editable,
    is_read_only,
    make_read_only,
)


class _Thing(Freezable):
    def __init__(self):
        self.value = 1
        self.items = [1, [2]]
        self.data = {"a": {"b": [3]}}
        self._prop = 0

    @property
    def prop(self):
        return self._prop

    @prop.setter
    def prop(self, value):
        self._prop = value


def test_editable_freezable_behaves_normally():
    thing = _Thing()
    thing.value = 2
    thing.prop = 3
    del thing.value
    assert thing.prop == 3
    assert not is_read_only(thing)


def test_make_read_only_refuses_every_change_with_the_reason():
    thing = make_read_only(_Thing(), "edit a copy")
    assert is_read_only(thing)
    with pytest.raises(ReadOnlyError, match="edit a copy"):
        thing.value = 2
    with pytest.raises(ReadOnlyError):
        thing.prop = 2
    with pytest.raises(ReadOnlyError):
        del thing.value
    with pytest.raises(ReadOnlyError):
        thing.new_attribute = 1


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t.items.append(1),
        lambda t: t.items.extend([1]),
        lambda t: t.items.insert(0, 1),
        lambda t: t.items.pop(),
        lambda t: t.items.remove(1),
        lambda t: t.items.reverse(),
        lambda t: t.items.sort(),
        lambda t: t.items.__setitem__(0, 5),
        lambda t: t.items.__delitem__(0),
        lambda t: t.items[1].append(1),
        lambda t: t.data.__setitem__("x", 1),
        lambda t: t.data.__delitem__("a"),
        lambda t: t.data.update({"x": 1}),
        lambda t: t.data.setdefault("x", 1),
        lambda t: t.data.pop("a"),
        lambda t: t.data.popitem(),
        lambda t: t.data.clear(),
        lambda t: t.data["a"]["b"].append(1),
    ],
)
def test_nested_lists_and_dicts_refuse_changes(change):
    thing = make_read_only(_Thing(), "read-only")
    with pytest.raises(ReadOnlyError):
        change(thing)
    assert thing.items == [1, [2]]
    assert thing.data == {"a": {"b": [3]}}


def test_in_place_operators_refuse_changes():
    thing = make_read_only(_Thing(), "read-only")
    items = thing.items
    with pytest.raises(ReadOnlyError):
        items += [1]
    with pytest.raises(ReadOnlyError):
        items *= 2


def test_read_only_containers_compare_and_serialize_as_plain_ones():
    thing = make_read_only(_Thing(), "read-only")
    assert isinstance(thing.items, ReadOnlyList) and isinstance(thing.data, ReadOnlyDict)
    assert thing.items == [1, [2]]
    assert json.loads(json.dumps(thing.data)) == {"a": {"b": [3]}}


@pytest.mark.parametrize("copier", [copy, deepcopy, editable, lambda d: d.copy()])
def test_copies_of_read_only_dicts_are_plain_and_fully_editable(copier):
    thing = make_read_only(_Thing(), "read-only")
    copied = copier(thing.data)
    assert type(copied) is dict and type(copied["a"]["b"]) is list
    copied["a"]["b"].append(4)
    assert thing.data == {"a": {"b": [3]}}


@pytest.mark.parametrize("copier", [copy, deepcopy, editable])
def test_copies_of_read_only_lists_are_plain_and_fully_editable(copier):
    thing = make_read_only(_Thing(), "read-only")
    copied = copier(thing.items)
    assert type(copied) is list and type(copied[1]) is list
    copied[1].append(4)
    assert thing.items == [1, [2]]


def test_make_read_only_never_changes_the_lists_and_dicts_it_was_given():
    nested = [2]
    thing = _Thing()
    thing.items = [1, nested]
    make_read_only(thing, "read-only")
    nested.append(3)  # -- The caller's list stays editable and is no longer reachable
    assert thing.items == [1, [2]]


def test_make_read_only_refuses_objects_it_cannot_protect():
    class _Opaque(object):
        pass

    thing = _Thing()
    thing.value = _Opaque()
    with pytest.raises(TypeError, match="Cannot make a _Opaque read-only"):
        make_read_only(thing, "read-only")


def test_shared_children_stay_shared_and_cycles_terminate():
    child = _Thing()
    parent = _Thing()
    parent.items = [child, child]
    child.data = {"parent": parent}
    make_read_only(parent, "read-only")
    assert parent.items[0] is parent.items[1]
    assert parent.items[0].data["parent"] is parent
    assert is_read_only(child)


def test_clear_and_copy_of_a_read_only_list():
    thing = make_read_only(_Thing(), "read-only")
    with pytest.raises(ReadOnlyError):
        thing.items.clear()
    copied = thing.items.copy()
    assert type(copied) is list
    copied.clear()
    assert thing.items == [1, [2]]


def test_read_only_containers_pickle_as_plain_ones():
    import pickle

    thing = make_read_only(_Thing(), "read-only")
    restored = pickle.loads(pickle.dumps({"items": thing.items, "data": thing.data}))
    assert restored == {"items": [1, [2]], "data": {"a": {"b": [3]}}}
    restored["data"]["a"]["b"].append(4)


def test_make_read_only_needs_a_message():
    with pytest.raises(ValueError, match="message"):
        make_read_only(_Thing(), "")


def test_numbering_a_read_only_object_says_to_update_PHX():
    """PHX 1.x numbers the Honeybee-PH objects it exports, so this is what its users see with Honeybee-PH 2."""
    thing = make_read_only(_Thing(), "edit a copy")
    with pytest.raises(ReadOnlyError, match="edit a copy\nIf this appeared during an export.* PHX is older than 2.0"):
        thing.id_num = 1
    with pytest.raises(ReadOnlyError, match="edit a copy$"):
        thing.value = 1
