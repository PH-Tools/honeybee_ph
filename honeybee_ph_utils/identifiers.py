# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Stable identifiers derived from text (the same in IronPython 2.7 and CPython 3), and identity without generated ones."""

from binascii import hexlify
from uuid import UUID, uuid5

try:
    from typing import Any, Dict
except ImportError:
    pass  # IronPython 2.7

# -- Part of the HBJSON and copy contract: never change this namespace or the encoding below.
_NAMESPACE = UUID("5ba295b9-826d-45f8-ba33-f28914bb277c")


def derived_id(kind, *fields):
    # type: (str, str) -> str
    """Return a stable UUID string for a kind of object and some text fields.

    Copies made with the same prefix from the same source derive the same identifier,
    so objects shared before a copy stay shared after it.

    Arguments:
    ----------
        * kind (str): What the identifier names, such as 'run' or 'ventilation_system'.
        * fields (str): The text it derives from, such as a prefix and a source identifier.

    Returns:
    --------
        * str: The UUID string.
    """
    # -- Hex-encode each field so any text, including separators and non-ASCII, stays unambiguous.
    encoded = [hexlify(field.encode("utf-8")).decode("ascii") for field in fields]
    return str(uuid5(_NAMESPACE, str(":".join([kind] + encoded))))


# -- Free-form JSON the user or a converter wrote: compared exactly as written.
_OPAQUE_KEYS = ("user_data", "assumptions")


def _is_generated(_identifier):
    # type: (Any) -> bool
    """True for a UUID, which Honeybee-PH generates when a file or component gives no identifier."""
    try:
        UUID(str(_identifier))
        return True
    except ValueError:
        return False


def without_nested_identifiers(_object_dict):
    # type: (Dict[str, Any]) -> Dict[str, Any]
    """Return a Honeybee-PH object's dict without the identifiers of the objects nested in it.

    Compare this to tell whether two copies of a shared object are the same: a nested
    object is remade, with a new random identifier, each time its component recomputes.
    A nested Honeybee-PH object's dict is recognized by its 'user_data' key. Free-form
    data ('user_data', climate 'assumptions') is kept exactly as written.

    Arguments:
    ----------
        * _object_dict (Dict[str, Any]): The object's to_dict().

    Returns:
    --------
        * Dict[str, Any]: A new dict. The object's own identifier is kept.
    """
    return _without_identifiers(_object_dict, True)


def _without_identifiers(_value, _top):
    # type: (Any, bool) -> Any
    if isinstance(_value, dict):
        d = dict((k, v if k in _OPAQUE_KEYS else _without_identifiers(v, False)) for k, v in _value.items())
        if not _top and "user_data" in d and "identifier" in d:
            child_id = d.pop("identifier")
            if "display_name" in d and d["display_name"] == child_id and _is_generated(child_id):
                del d["display_name"]  # -- A name that only repeats the generated identifier
        return d
    if isinstance(_value, (list, tuple)):
        return [_without_identifiers(v, False) for v in _value]
    return _value
