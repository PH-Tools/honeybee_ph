# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Aperture Passive House (PH) Properties."""

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee_energy_ph.construction.window import PhApertureInstallType
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy_ph:\n\t{}".format(e))

try:
    from honeybee_ph_utils.validation import require_dict, require_finite_float, require_int, require_text
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

_VALID_APERTURE_PROP_TYPES = ("AperturePhProperties", "AperturePhPropertiesAbridged")


class AperturePsiInstalls(object):
    """Per-edge Psi-Install 'Install Type' assignments for a single Aperture.

    Each side (top / right / bottom / left, matching PhWindowFrame element order)
    optionally holds a PhApertureInstallType. A side left as None inherits the
    psi-install value from the Aperture construction's frame element for that side.
    """

    SIDES = ("top", "right", "bottom", "left")

    def __init__(self):
        self.top = None  # type: Optional[PhApertureInstallType]
        self.right = None  # type: Optional[PhApertureInstallType]
        self.bottom = None  # type: Optional[PhApertureInstallType]
        self.left = None  # type: Optional[PhApertureInstallType]

    @property
    def any_assigned(self):
        # type: () -> bool
        """Return True if any side has an Install Type assigned."""
        return any(getattr(self, side) is not None for side in self.SIDES)

    def get_side(self, _side):
        # type: (str) -> Optional[PhApertureInstallType]
        """Return the Install Type assigned to a side ('top' | 'right' | 'bottom' | 'left'), or None."""
        if _side not in self.SIDES:
            raise ValueError("Side must be one of {}. Got: '{}'".format(self.SIDES, _side))
        return getattr(self, _side)

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}
        for side in self.SIDES:
            install_type = getattr(self, side)
            if install_type is not None:
                d[side] = install_type.to_dict()
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> AperturePsiInstalls
        require_dict(_input_dict, "install_types")
        unknown_sides = sorted(k for k in _input_dict if k not in cls.SIDES)
        if unknown_sides:
            raise ValueError(
                "Unknown install_types side(s): {}. Expected keys from {}.".format(unknown_sides, cls.SIDES)
            )

        new_obj = cls()
        for side in cls.SIDES:
            install_type_dict = _input_dict.get(side, None)
            if install_type_dict is not None:
                require_dict(install_type_dict, "install_types.{}".format(side))
                setattr(new_obj, side, PhApertureInstallType.from_dict(install_type_dict))
        return new_obj

    def duplicate(self):
        # type: () -> AperturePsiInstalls
        return self.__copy__()

    def __copy__(self):
        # type: () -> AperturePsiInstalls
        new_obj = self.__class__()
        for side in self.SIDES:
            install_type = getattr(self, side)
            if install_type is not None:
                setattr(new_obj, side, install_type.duplicate())
        return new_obj

    def __str__(self):
        return "{}({})".format(
            self.__class__.__name__,
            ", ".join("{}={!r}".format(side, getattr(self, side)) for side in self.SIDES),
        )

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class ShadingDimensions(object):
    """PHPP Style shading dimension info"""

    def __init__(self):
        # Horizon Shading
        self.h_hori = None  # type: Optional[float]
        self.d_hori = None  # type: Optional[float]

        # Side Reveal
        self.o_reveal = None  # type: Optional[float]
        self.d_reveal = None  # type: Optional[float]

        # Overhangs
        self.o_over = None  # type: Optional[float]
        self.d_over = None  # type: Optional[float]

    def __copy__(self, new_host=None):
        # type: (Any) -> ShadingDimensions

        new_obj = ShadingDimensions()

        new_obj.d_hori = self.d_hori
        new_obj.h_hori = self.h_hori
        new_obj.d_reveal = self.d_reveal
        new_obj.o_reveal = self.o_reveal
        new_obj.d_over = self.d_over
        new_obj.o_over = self.o_over

        return new_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> ShadingDimensions
        return self.__copy__(new_host=new_host)

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}

        d["d_hori"] = self.d_hori
        d["h_hori"] = self.h_hori
        d["d_reveal"] = self.d_reveal
        d["o_reveal"] = self.o_reveal
        d["d_over"] = self.d_over
        d["o_over"] = self.o_over

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict) -> ShadingDimensions
        require_dict(_input_dict, "ShadingDimensions")
        new_obj = cls()

        # -- Use get: an Aperture outside an HB Room was not read before 2.0.8, so its dict may be incomplete (#255).
        new_obj.d_hori = require_finite_float(_input_dict.get("d_hori", None), "d_hori", allow_none=True)
        new_obj.h_hori = require_finite_float(_input_dict.get("h_hori", None), "h_hori", allow_none=True)
        new_obj.d_reveal = require_finite_float(_input_dict.get("d_reveal", None), "d_reveal", allow_none=True)
        new_obj.o_reveal = require_finite_float(_input_dict.get("o_reveal", None), "o_reveal", allow_none=True)
        new_obj.d_over = require_finite_float(_input_dict.get("d_over", None), "d_over", allow_none=True)
        new_obj.o_over = require_finite_float(_input_dict.get("o_over", None), "o_over", allow_none=True)

        return new_obj


class AperturePhProperties(object):
    def __init__(self, _host):
        self._host = _host
        self.id_num = 0
        self.winter_shading_factor = 0.75
        self.summer_shading_factor = 0.75
        self.shading_dimensions = None  # type: Optional[ShadingDimensions]
        self.variant_type = "_unnamed_type_"
        self.install_depth = 0.1016  # m
        self.default_monthly_shading_correction_factor = 1.0
        self.install_types = AperturePsiInstalls()

    @property
    def host(self):
        return self._host

    def duplicate(self, new_host=None):
        # type: (Any) -> AperturePhProperties
        _host = new_host or self._host
        new_properties_obj = AperturePhProperties(_host)
        new_properties_obj.id_num = self.id_num

        new_properties_obj.winter_shading_factor = self.winter_shading_factor
        new_properties_obj.summer_shading_factor = self.summer_shading_factor
        if self.shading_dimensions:
            new_properties_obj.shading_dimensions = self.shading_dimensions.duplicate(self)
        new_properties_obj.variant_type = self.variant_type
        new_properties_obj.install_depth = self.install_depth
        new_properties_obj.default_monthly_shading_correction_factor = self.default_monthly_shading_correction_factor
        new_properties_obj.install_types = self.install_types.duplicate()

        return new_properties_obj

    def ToString(self):
        return self.__repr__()

    def __repr__(self):
        return "HB-Aperture Passive House Properties: [host: {}]".format(self.host.display_name)

    def to_dict(self, abridged=False):
        # type: (bool) -> Dict[str, Dict[str, Any]]
        d = {}
        d["type"] = "AperturePhProperties" if not abridged else "AperturePhPropertiesAbridged"
        d["id_num"] = self.id_num
        d["winter_shading_factor"] = self.winter_shading_factor
        d["summer_shading_factor"] = self.summer_shading_factor
        if self.shading_dimensions:
            d["shading_dims"] = self.shading_dimensions.to_dict()
        d["variant_type"] = self.variant_type
        d["install_depth"] = self.install_depth
        d["default_monthly_shading_correction_factor"] = self.default_monthly_shading_correction_factor
        if self.install_types.any_assigned:
            d["install_types"] = self.install_types.to_dict()

        return {"ph": d}

    @classmethod
    def from_dict(cls, _input_dict, host):
        # type: (Dict[str, Any], Any) -> AperturePhProperties
        require_dict(_input_dict, "AperturePhProperties")
        obj_type = _input_dict.get("type")
        if obj_type != "AperturePhProperties":
            raise ValueError("Expected AperturePhProperties. Got {!r}.".format(obj_type))

        for required_key in ("id_num", "winter_shading_factor", "summer_shading_factor", "variant_type"):
            if required_key not in _input_dict:
                raise KeyError(required_key)

        new_prop = cls(host)
        new_prop.apply_properties_from_dict(_input_dict)
        return new_prop

    def apply_properties_from_dict(self, _aperture_prop_dict):
        # type: (Dict[str, Any]) -> None
        """Apply properties from an AperturePhPropertiesAbridged dictionary.

        Arguments:
        ----------
            * _aperture_prop_dict (dict): The Aperture's 'ph' dictionary from an HB Model.
        """
        require_dict(_aperture_prop_dict, "AperturePhProperties")
        if "type" in _aperture_prop_dict and _aperture_prop_dict["type"] not in _VALID_APERTURE_PROP_TYPES:
            raise ValueError(
                "Expected one of {}. Got {!r}.".format(_VALID_APERTURE_PROP_TYPES, _aperture_prop_dict["type"])
            )

        id_num = require_int(_aperture_prop_dict["id_num"], "id_num") if "id_num" in _aperture_prop_dict else 0
        # -- Use get: an Aperture outside an HB Room was not read before 2.0.8, so its dict may be incomplete (#255).
        # -- Seasonal shading factors allow None because Grasshopper's shading-dimensions solver writes None.
        winter_shading_factor = (
            require_finite_float(_aperture_prop_dict["winter_shading_factor"], "winter_shading_factor", allow_none=True)
            if "winter_shading_factor" in _aperture_prop_dict
            else 0.75
        )
        summer_shading_factor = (
            require_finite_float(_aperture_prop_dict["summer_shading_factor"], "summer_shading_factor", allow_none=True)
            if "summer_shading_factor" in _aperture_prop_dict
            else 0.75
        )
        variant_type = (
            require_text(_aperture_prop_dict["variant_type"], "variant_type")
            if "variant_type" in _aperture_prop_dict
            else "_unnamed_type_"
        )

        # Use get to ensure backwards compatibility for now
        install_depth = (
            require_finite_float(_aperture_prop_dict["install_depth"], "install_depth")
            if "install_depth" in _aperture_prop_dict
            else 0.1016
        )  # default = 4in.

        # -- to_dict() leaves out 'shading_dims' and 'install_types' when they are not set, so a missing key clears them.
        shading_dim_dict = _aperture_prop_dict.get("shading_dims", None)
        if shading_dim_dict is None:
            shading_dimensions = None
        else:
            require_dict(shading_dim_dict, "shading_dims")
            shading_dimensions = ShadingDimensions.from_dict(shading_dim_dict) if shading_dim_dict else None

        default_monthly_shading_correction_factor = (
            require_finite_float(
                _aperture_prop_dict["default_monthly_shading_correction_factor"],
                "default_monthly_shading_correction_factor",
            )
            if "default_monthly_shading_correction_factor" in _aperture_prop_dict
            else 1.0
        )

        # Use get to ensure backwards compatibility: older HBJSON has no install_types
        install_types_dict = _aperture_prop_dict.get("install_types", None)
        if install_types_dict is None:
            install_types = AperturePsiInstalls()
        else:
            require_dict(install_types_dict, "install_types")
            install_types = AperturePsiInstalls.from_dict(install_types_dict)

        self.id_num = id_num
        self.winter_shading_factor = winter_shading_factor
        self.summer_shading_factor = summer_shading_factor
        self.variant_type = variant_type
        self.install_depth = install_depth
        self.shading_dimensions = shading_dimensions
        self.default_monthly_shading_correction_factor = default_monthly_shading_correction_factor
        self.install_types = install_types

        return None

    def _copy_applied_properties_from(self, other):
        # type: (AperturePhProperties) -> None
        """Copy preflight-validated Aperture properties from a staged AperturePhProperties instance."""
        self.id_num = other.id_num
        self.winter_shading_factor = other.winter_shading_factor
        self.summer_shading_factor = other.summer_shading_factor
        self.shading_dimensions = other.shading_dimensions
        self.variant_type = other.variant_type
        self.install_depth = other.install_depth
        self.default_monthly_shading_correction_factor = other.default_monthly_shading_correction_factor
        self.install_types = other.install_types
