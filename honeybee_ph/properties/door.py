# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Door Passive House (PH) Properties."""

try:
    from typing import Any, Dict
except ImportError:
    pass  # Python 2.7

try:
    from honeybee_ph_utils.validation import require_bool, require_dict, require_int
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

_VALID_DOOR_PROP_TYPES = ("DoorPhProperties", "DoorPhPropertiesAbridged")


class DoorPhProperties(object):
    """Passive House properties of a Honeybee Door.

    Attributes:
        id_num (int): The ID number of the Door.
        is_exterior_door (bool): True for a door that people use to enter or leave the
            building. False for any other opaque element which is modeled as a Honeybee
            Door, such as a through-wall equipment sleeve or a panel. Default: True.
    """

    def __init__(self, _host):
        # type: (Any) -> None
        self._host = _host
        self.id_num = 0
        self.is_exterior_door = True

    @property
    def host(self):
        # type: () -> Any
        """The Honeybee Door that these properties belong to."""
        return self._host

    def __copy__(self, new_host=None):
        # type: (Any) -> DoorPhProperties
        _host = new_host or self._host
        new_properties_obj = DoorPhProperties(_host)
        new_properties_obj.id_num = self.id_num
        new_properties_obj.is_exterior_door = self.is_exterior_door

        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> DoorPhProperties
        """Return a copy of these properties, on the new host if one is given."""
        return self.__copy__(new_host=new_host)

    def ToString(self):
        return self.__repr__()

    def __repr__(self):
        return "HB-Door Passive House Properties: [host: {}]".format(getattr(self.host, "display_name", None))

    def to_dict(self, abridged=False):
        # type: (bool) -> Dict[str, Dict[str, Any]]
        """Return the properties as a dictionary, under the 'ph' key."""
        d = {}
        d["type"] = "DoorPhProperties" if not abridged else "DoorPhPropertiesAbridged"
        d["id_num"] = self.id_num
        d["is_exterior_door"] = self.is_exterior_door

        return {"ph": d}

    @classmethod
    def from_dict(cls, _input_dict, host):
        # type: (Dict[str, Any], Any) -> DoorPhProperties
        """Return new DoorPhProperties from a DoorPhProperties (or Abridged) dictionary."""
        require_dict(_input_dict, "DoorPhProperties")
        obj_type = _input_dict.get("type")
        if obj_type not in _VALID_DOOR_PROP_TYPES:
            raise ValueError("Expected one of {}. Got {!r}.".format(_VALID_DOOR_PROP_TYPES, obj_type))

        new_prop = cls(host)
        new_prop.apply_properties_from_dict(_input_dict)

        return new_prop

    def apply_properties_from_dict(self, _door_prop_dict):
        # type: (Dict[str, Any]) -> None
        """Apply properties from a DoorPhPropertiesAbridged dictionary.

        Arguments:
        ----------
            * _door_prop_dict (dict): A DoorPhPropertiesAbridged dictionary loaded from
                the Door object itself.

        Returns:
        --------
            * None
        """
        require_dict(_door_prop_dict, "DoorPhProperties")
        if "type" in _door_prop_dict and _door_prop_dict["type"] not in _VALID_DOOR_PROP_TYPES:
            raise ValueError("Expected one of {}. Got {!r}.".format(_VALID_DOOR_PROP_TYPES, _door_prop_dict["type"]))

        id_num = require_int(_door_prop_dict["id_num"], "id_num") if "id_num" in _door_prop_dict else 0
        is_exterior_door = (
            require_bool(_door_prop_dict["is_exterior_door"], "is_exterior_door")
            if "is_exterior_door" in _door_prop_dict
            else True
        )

        self.id_num = id_num
        self.is_exterior_door = is_exterior_door

        return None

    def _copy_applied_properties_from(self, other):
        # type: (DoorPhProperties) -> None
        """Copy preflight-validated Door properties from a staged DoorPhProperties instance."""
        self.id_num = other.id_num
        self.is_exterior_door = other.is_exterior_door
