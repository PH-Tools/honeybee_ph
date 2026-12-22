# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Make a Honeybee-PH object, and everything it holds, read-only so many HB Rooms can share it."""

import uuid
import weakref
from copy import deepcopy

try:
    from typing import Any, Dict
except ImportError:
    pass  # IronPython 2.7

try:
    _SCALARS = (type(None), bool, int, long, float, str, unicode, uuid.UUID, type)  # type: ignore
except NameError:
    _SCALARS = (type(None), bool, int, float, str, uuid.UUID, type)

try:
    from ladybug_geometry.geometry3d.line import LineSegment3D
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
    from ladybug_geometry.geometry3d.polyline import Polyline3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee_ph_utils.format_version import HOW_TO_UPDATE
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

# -- Ladybug geometry never changes after it is made (every transform returns a new
# -- object), so a read-only object can hold it as it is.
_SCALARS = _SCALARS + (Point3D, Vector3D, LineSegment3D, Polyline3D)

# -- id(obj) -> (weak reference, message naming how to edit a copy). Kept off the objects, so
# -- vars(), copy() and deepcopy() never carry it: every copy is editable.
_READ_ONLY = {}  # type: Dict[int, Any]


def _reason(obj):
    # type: (Any) -> Any
    """Return the message if obj is a read-only Freezable, else None."""
    entry = _READ_ONLY.get(id(obj))
    if entry is not None and entry[0]() is obj:
        return entry[1]
    return None


def _refusal(obj, name):
    # type: (Any, str) -> str
    """Return the message for a refused write to one attribute of a read-only object."""
    reason = _reason(obj)
    if name == "id_num":  # -- PHX 1.x numbers what it exports, so this is where its users learn to update it.
        reason += (
            "\nIf this appeared during an export, nothing was exported because the installed PHX is older than 2.0 "
            "and cannot read Honeybee-PH 2. Update it:\n" + HOW_TO_UPDATE
        )
    return reason


class ReadOnlyError(AttributeError):
    """Raised on any attempt to change a read-only object, list or dict."""


class Freezable(object):
    """Mixin for classes whose instances can be made read-only with make_read_only().

    A read-only instance refuses every attribute assignment and deletion, including
    property setters. Editable instances behave exactly as before.
    """

    __slots__ = ()

    def __setattr__(self, name, value):
        if id(self) in _READ_ONLY and _reason(self) is not None:
            raise ReadOnlyError(_refusal(self, name))
        object.__setattr__(self, name, value)

    def __delattr__(self, name):
        if id(self) in _READ_ONLY and _reason(self) is not None:
            raise ReadOnlyError(_reason(self))
        object.__delattr__(self, name)


# -- For a list or dict rebuilt from its items alone, as dataclasses.asdict() does with PHX objects.
_REBUILT_MESSAGE = "This is read-only. Copy it with copy.copy() and edit the copy."


def _refuse(self, *args, **kwargs):
    raise ReadOnlyError(self._reason)


class ReadOnlyList(list):
    """A list that refuses changes. copy() and deepcopy() return an editable plain list."""

    def __init__(self, items, reason=_REBUILT_MESSAGE):
        list.__init__(self, items)
        self.__dict__["_reason"] = reason

    __setitem__ = __delitem__ = __iadd__ = __imul__ = _refuse
    append = extend = insert = pop = remove = reverse = sort = clear = _refuse
    __setslice__ = __delslice__ = _refuse  # -- IronPython 2.7

    def copy(self):
        return editable(self)

    def __copy__(self):
        return editable(self)

    def __deepcopy__(self, memo):
        return editable(self)

    def __reduce__(self):
        return (list, (list(self),))  # -- Pickles as a plain list


class ReadOnlyDict(dict):
    """A dict that refuses changes. copy() and deepcopy() return an editable plain dict."""

    def __init__(self, items, reason=_REBUILT_MESSAGE):
        dict.__init__(self, items)
        self.__dict__["_reason"] = reason

    __setitem__ = __delitem__ = __ior__ = _refuse
    clear = pop = popitem = setdefault = update = _refuse

    def copy(self):
        return editable(self)

    def __copy__(self):
        return editable(self)

    def __deepcopy__(self, memo):
        return editable(self)

    def __reduce__(self):
        return (dict, (dict(self),))  # -- Pickles as a plain dict


def is_read_only(obj):
    # type: (Any) -> bool
    """Return True if obj was made read-only by make_read_only()."""
    if isinstance(obj, (ReadOnlyList, ReadOnlyDict)):
        return True
    return _reason(obj) is not None


def make_read_only(obj, reason):
    # type: (Any, str) -> Any
    """Make obj and everything it holds read-only, in place, and return it.

    Freezable objects refuse changes from then on. Lists and dicts held by them are
    replaced with read-only versions. Anything else must be an immutable value, or
    TypeError is raised, so the protection never has a silent gap.

    Arguments:
    ----------
        * obj (Any): A Freezable object, list, dict, tuple or immutable value.
        * reason (str): The error message for any later change, naming how to edit a copy.

    Returns:
    --------
        * Any: obj itself, or a read-only list or dict replacing it.
    """
    if not reason:
        raise ValueError("make_read_only needs a message that says how to edit a copy.")
    return _freeze(obj, reason, {})


def _freeze(obj, reason, done):
    # type: (Any, str, Dict[int, Any]) -> Any
    if isinstance(obj, _SCALARS):
        return obj
    if id(obj) in done:
        return done[id(obj)]
    if isinstance(obj, (ReadOnlyList, ReadOnlyDict)):
        return obj
    if isinstance(obj, list):
        frozen = ReadOnlyList([_freeze(v, reason, done) for v in obj], reason)
    elif isinstance(obj, dict):
        frozen = ReadOnlyDict([(k, _freeze(v, reason, done)) for k, v in obj.items()], reason)
    elif isinstance(obj, tuple):
        frozen = tuple(_freeze(v, reason, done) for v in obj)
    elif isinstance(obj, Freezable):
        done[id(obj)] = obj
        if not is_read_only(obj):
            state = obj.__dict__
            for key in list(state):
                state[key] = _freeze(state[key], reason, done)
            key = id(obj)
            _READ_ONLY[key] = (weakref.ref(obj, lambda _ref, _key=key: _forget(_key, _ref)), reason)
        return obj
    else:
        raise TypeError(
            "Cannot make a {} read-only. Only Honeybee-PH objects, lists, dicts and plain "
            "values can be shared between HB Rooms.".format(type(obj).__name__)
        )
    done[id(obj)] = frozen
    return frozen


def _forget(key, ref):
    # type: (int, Any) -> None
    """Drop a collected object's entry, unless a new object already reuses its id."""
    entry = _READ_ONLY.get(key)
    if entry is not None and entry[0] is ref:
        del _READ_ONLY[key]


def editable(obj):
    # type: (Any) -> Any
    """Return an editable deep copy of a read-only list or dict, or of anything else deepcopy handles."""
    if isinstance(obj, ReadOnlyList):
        return [editable(v) for v in obj]
    if isinstance(obj, ReadOnlyDict):
        return dict((k, editable(v)) for k, v in obj.items())
    return deepcopy(obj)
