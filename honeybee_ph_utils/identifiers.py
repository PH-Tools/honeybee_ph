# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Stable identifiers derived from text, the same in IronPython 2.7 and CPython 3."""

from binascii import hexlify
from uuid import UUID, uuid5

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
