# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Door Passive House (PH) Properties."""

try:
    from typing import Any, Dict
except ImportError:
    pass  # Python 2.7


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
        valid_types = ("DoorPhProperties", "DoorPhPropertiesAbridged")
        if _input_dict["type"] not in valid_types:
            raise ValueError("Expected one of {}. Got {}.".format(valid_types, _input_dict["type"]))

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
        self.id_num = _door_prop_dict.get("id_num", 0)
        self.is_exterior_door = _door_prop_dict.get("is_exterior_door", True)

        return None

    def _copy_applied_properties_from(self, other):
        # type: (DoorPhProperties) -> None
        """Copy preflight-validated Door properties from a staged DoorPhProperties instance."""
        self.id_num = other.id_num
        self.is_exterior_door = other.is_exterior_door
