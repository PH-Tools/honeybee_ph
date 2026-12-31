# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Face Passive House (PH) Properties."""

from numbers import Real

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # Python 2.7


class FacePhProperties(object):
    """Passive House properties of one Honeybee Face."""

    def __init__(self, _host):
        self._host = _host
        self.id_num = 0
        self._opaque_shading_factor = None  # type: Optional[float]

    @property
    def host(self):
        return self._host

    @property
    def opaque_shading_factor(self):
        # type: () -> Optional[float]
        """Dimensionless fraction of incident solar radiation retained on the opaque Face.

        Zero means fully shaded and one means no reduction. None omits the
        field from HBJSON and leaves the export default in effect.
        """
        return self._opaque_shading_factor

    @opaque_shading_factor.setter
    def opaque_shading_factor(self, value):
        # type: (Optional[float]) -> None
        if value is None:
            self._opaque_shading_factor = None
            return
        if isinstance(value, bool) or not isinstance(value, Real) or not 0 <= value <= 1:
            raise ValueError("opaque_shading_factor must be a finite number from 0 to 1 inclusive, or None.")
        self._opaque_shading_factor = float(value)

    def __copy__(self, new_host=None):
        # type: (Any) -> FacePhProperties
        _host = new_host or self._host
        new_properties_obj = FacePhProperties(_host)
        new_properties_obj.id_num = self.id_num
        new_properties_obj.opaque_shading_factor = self.opaque_shading_factor

        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> FacePhProperties
        return self.__copy__(new_host=new_host)

    def ToString(self):
        return self.__repr__()

    def __repr__(self):
        return "Face Passive House Properties: [host: {}]".format(self.host.display_name)

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]
        # -- Blank properties write nothing inside a Model (#247).
        if abridged and not self.id_num and self.opaque_shading_factor is None:
            return {}

        d = {}
        t = "FacePhProperties" if not abridged else "FacePhPropertiesAbridged"
        d.update({"type": t})
        d.update({"id_num": self.id_num})
        if self.opaque_shading_factor is not None:
            d["opaque_shading_factor"] = self.opaque_shading_factor

        return {"ph": d}

    @classmethod
    def from_dict(cls, data, host):
        # type: (dict, Any) -> FacePhProperties
        assert data["type"] == "FacePhProperties", "Expected FacePhProperties. Got {}.".format(data["type"])

        new_prop = cls(host)
        new_prop.apply_properties_from_dict(data)

        return new_prop

    def apply_properties_from_dict(self, _face_prop_dict):
        # type: (Optional[Dict[str, Any]]) -> None
        """Apply full or abridged Face properties, resetting missing values.

        Arguments:
        ----------
            * _face_prop_dict (Optional[dict]): The Face's 'ph' dictionary from an HB Model, or None.

        Returns:
        --------
            * None
        """
        # -- '_face_prop_dict' is None when the file has no 'ph' dict (#247).
        data = _face_prop_dict or {}
        self.opaque_shading_factor = data.get("opaque_shading_factor")
        self.id_num = data.get("id_num", 0)
        return None

    def _copy_applied_properties_from(self, other):
        # type: (FacePhProperties) -> None
        """Copy preflight-validated Face properties from a staged FacePhProperties instance."""
        self._opaque_shading_factor = other._opaque_shading_factor
        self.id_num = other.id_num
