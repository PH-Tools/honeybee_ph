# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""The Honeybee-PH file format of an HB Model dict (HBJSON), and the check that this version can read it.

A Model writes 'format_version' in both its 'ph' and its 'ph_hvac' properties:

* 1: Honeybee-PH 1.x. These files have no 'format_version'. Each HB Room or Building Segment embeds
  what it uses, and the Model lists its Building Segments in 'bldg_segments'.
* 2: Honeybee-PH 2.x. Shared objects are written once at the Model and linked by identifier. The Model
  lists its Building Segments in 'building_segments'. Released 1.x readers require 'bldg_segments',
  so they stop on a format 2 file instead of loading it without its systems.

Raise FORMAT_VERSION only when older readers can no longer read a new file correctly. An added field
that they can ignore does not need it. It is not the package version. Every later format must keep
'format_version' where it is now, or the readers already released cannot recognize the file.
"""

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # Python 2.7

FORMAT_VERSION = 2

# -- Shared by every message that ends in "your packages do not match".
HOW_TO_UPDATE = (
    "  - Rhino / Grasshopper: download and run the latest hbph_installer.ghx from "
    "https://github.com/PH-Tools/honeybee_grasshopper_ph/releases/latest and restart Rhino.\n"
    "  - Python: pip install --upgrade honeybee-ph PHX"
)

try:
    _INTEGERS = (int, long)  # type: ignore # noqa: F821
except NameError:
    _INTEGERS = (int,)


def read_format_version(properties_dict):
    # type: (Dict[str, Any]) -> Optional[int]
    """Return the 'format_version' of a Model's 'ph' or 'ph_hvac' dict, or None for a v1 file.

    Raises ValueError for a format this version of Honeybee-PH cannot read.
    """
    version = properties_dict.get("format_version")
    if version is None or version == FORMAT_VERSION:
        return version
    if isinstance(version, _INTEGERS) and version > FORMAT_VERSION:
        raise ValueError(
            "This HB Model was saved by a newer version of Honeybee-PH, in file format {}. The version "
            "installed here reads formats 1 to {}, so nothing was loaded. The file is not damaged.\n"
            "To open it, update Honeybee-PH and PHX, then load the file again:\n"
            "{}".format(version, FORMAT_VERSION, HOW_TO_UPDATE)
        )
    raise ValueError(
        "This HB Model has an invalid Honeybee-PH 'format_version': {!r}. Export the HB Model again.".format(version)
    )


def check_model_format_version(data):
    # type: (Dict[str, Any]) -> None
    """Raise ValueError if an HB Model dict was written in a format this version cannot read.

    Reads nothing but the version, so it works whatever else a later format changes.
    """
    properties = data.get("properties") or {}
    for extension in ("ph", "ph_hvac"):
        properties_dict = properties.get(extension)
        if isinstance(properties_dict, dict):
            read_format_version(properties_dict)
