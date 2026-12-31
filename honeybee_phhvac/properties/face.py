# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-PH-HVAC Face Properties."""

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # Python 2.7

try:
    from honeybee.properties import FaceProperties
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph_utils.validation import require_dict
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

_VALID_FACE_HVAC_PROP_TYPES = ("FacePhHvacProperties", "FacePhHvacPropertiesAbridged")


class FacePhHvacProperties(object):
    def __init__(self, _host):
        # type: (Optional[FaceProperties]) -> None
        self._host = _host

    @property
    def host(self):
        # type: () -> Optional[FaceProperties]
        return self._host

    def __copy__(self, new_host=None):
        # type: (Optional[FaceProperties]) -> FacePhHvacProperties
        _host = new_host or self._host
        new_properties_obj = FacePhHvacProperties(_host)
        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> FacePhHvacProperties
        return self.__copy__(new_host=new_host)

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]
        # -- Blank properties write nothing inside a Model (#247).
        if abridged:
            return {}

        return {"ph_hvac": {"type": "FacePhHvacProperties"}}

    @classmethod
    def from_dict(cls, _dict, host):
        # type: (dict[str, Any], Any) -> FacePhHvacProperties
        if _dict["type"] not in ("FacePhHvacProperties", "FacePhHvacPropertiesAbridged"):
            raise ValueError(
                "Expected FacePhHvacProperties or FacePhHvacPropertiesAbridged. Got {}.".format(_dict["type"])
            )
        new_prop = cls(host)
        return new_prop

    def apply_properties_from_dict(self, data):
        # type: (Optional[Dict[str, Any]]) -> None
        if data is None:
            return None
        require_dict(data, "FacePhHvacProperties")
        if "type" in data and data["type"] not in _VALID_FACE_HVAC_PROP_TYPES:
            raise ValueError("Expected one of {}. Got {!r}.".format(_VALID_FACE_HVAC_PROP_TYPES, data["type"]))
        return None
