# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""PHI Certification Settings Class."""

from copy import copy

try:
    from typing import Any, Dict, Optional, Type, Union
except ImportError:
    pass  # IronPython 2.7

try:
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee_ph import _base
    from honeybee_ph_utils import enumerables
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

# -----------------------------------------------------------------------------


class EnumProperty(object):
    """Descriptor for creating and managing the PHI-Cert Enum items.

    This Descriptor will create a new Enum type when it is called using the
    attribute name and the phpp_version #, This new enum will be used to manage
    the allowable values and clean / filter the user inputs.

    Attributes:
        allowed_inputs (Dict[str, Dict[int, List]]): Mapping of attribute names to PHPP version-specific allowed values.
        attribute_name (str): The name of the attribute this descriptor manages.
        phpp_version (int): The PHPP version number (9 or 10).
        enum (Type[enumerables.CustomEnum]): The dynamically created enum class for validation.
    """

    allowed_inputs = {  # type: Dict[str, Dict[int, List]]
        "building_category_type": {
            9: [
                "1-RESIDENTIAL BUILDING",
                "2-NON-RESIDENTIAL BUILDING",
            ],
            10: [],
        },
        "building_use_type": {
            9: [
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "10-DWELLING",
                "11-NURSING HOME / STUDENTS",
                "12-OTHER",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "20-OFFICE / ADMIN. BUILDING",
                "21-SCHOOL",
                "22-OTHER",
            ],
            10: [
                "_",  # PHPP is so stupid. Who did the numbering?... sheesh...
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "10-RESIDENTIAL BUILDING: RESIDENTIAL (DEFAULT)",
                "_",
                "12-RESIDENTIAL BUILDING: OTHER",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "20-NON-RES BUILDING: OFFICE/ADMINISTRATION",
                "21-NON-RES BUILDING: SCHOOL HALF-DAYS (< 7 H)",
                "22-NON-RES BUILDING: SCHOOL FULL-TIME (≥ 7 H)",
                "23-NON-RES.: OTHER",
            ],
        },
        "ihg_type": {
            9: [
                "1-USER DETERMINED",  # No interstitial dash in PHPP 9
                "2-STANDARD",
                "3-PHPP CALCULATION ('IHG' WORKSHEET)",
                "4-PHPP CALCULATION ('IHG NON-RES' WORKSHEET)",
            ],
            10: [
                "1-USER-DEFINED",
                "2-STANDARD",
                "3-PHPP-CALCULATION ('IHG' WORKSHEET)",
                "4-PHPP-CALCULATION ('IHG NON-RES' WORKSHEET)",
            ],
        },
        "occupancy_type": {
            9: [
                "1-STANDARD (ONLY FOR RESIDENTIAL BUILDINGS)",
                "2-USER DETERMINED",
            ],
            10: [],
        },
        "certification_type": {
            9: [
                "1-PASSIVE HOUSE",
                "2-ENERPHIT",
                "3-PHI LOW ENERGY BUILDING",
                "4-OTHER",
            ],
            10: [
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "10-PASSIVE HOUSE",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "21-ENERPHIT (COMPONENT METHOD)",
                "22-ENERPHIT (ENERGY DEMAND METHOD)",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "30-PHI LOW ENERGY BUILDING",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "40-OTHER",
            ],
        },
        "certification_class": {
            9: [
                "1-CLASSIC",
                "2-PLUS",
                "3-PREMIUM",
            ],
            10: [
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "10-CLASSIC | PER (RENEWABLE)",
                "11-CLASSIC | PE (NON-RENEWABLE)",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "20-PLUS | PER (RENEWABLE)",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "_",
                "30-PREMIUM | PER (RENEWABLE)",
            ],
        },
        "primary_energy_type": {
            9: [
                "1-PE (NON-RENEWABLE)",
                "2-PER (RENEWABLE)",
            ],
            10: [
                "1-STANDARD",
                "2-PROJECT-SPECIFIC",
            ],
        },
        "enerphit_type": {
            9: [
                "1-COMPONENT METHOD",
                "2-ENERGY DEMAND METHOD",
            ],
            10: [],
        },
        "retrofit_type": {
            9: [
                "1-NEW BUILDING",
                "2-RETROFIT",
                "3-STEP-BY-STEP RETROFIT",
            ],
            10: [
                "1-NEW BUILDING",
                "2-RETROFIT",
                "3-STAGED RETROFIT",
            ],
        },
    }

    def __init__(self, attribute_name, _phpp_version=9):
        # type: (str, int) -> None
        self.attribute_name = attribute_name  # normally the same as the Class Attribute
        self.phpp_version = _phpp_version
        self.enum = self._create_enum_class()
        self.enum.allowed = self.allowed_inputs[self.attribute_name][self.phpp_version]
        if "_" in self.enum.allowed:
            self.enum._placeholders = ("_",)

    def _create_enum_class(self):
        # type: () -> Type[enumerables.CustomEnum]
        """Create a new Enum based on the type of value."""
        return type("{}_phpp_v{}".format(self.attribute_name, self.phpp_version), (enumerables.CustomEnum,), {})

    def __set__(self, instance, value):
        # type: (Any, Optional[Union[str, int]]) -> None
        """Validate the input value and, if it is allowed, set the enum on the instance __dict__.

        An empty input (None | "" | 0) is ignored and leaves the existing value in place.
        A rejected input raises, and also leaves the existing value in place.

        Arguments:
        ----------
            * instance (Any): The descriptor class variable.
            * value (Optional[Union[str, int]]): The value to validate and set.
        """

        if not value:
            return

        new_value = self.enum(value)
        instance.__dict__[self.attribute_name] = new_value

    def __get__(self, instance, owner):
        # type: (Any, Any) -> enumerables.CustomEnum
        """Return the enum instance for the descriptor attribute.

        Arguments:
        ----------
            * instance (Any): The descriptor class variable.
            * owner (Any): The Class which has the descriptor as a class variable.

        Returns:
        --------
            * enumerables.CustomEnum: The Enum Instance object.
        """
        return instance.__dict__[self.attribute_name]

    def __str__(self):
        return "Validated[{}](storage_name={})".format(self.__class__.__name__, self.attribute_name)


# -----------------------------------------------------------------------------


class _PHPPSettingsBase(object):
    """Base class with methods for use by PHPP-Settings objects.

    Attributes:
        phpp_version (int): The PHPP version number (default 9).
        tfa_override (Optional[float]): Optional override for the treated floor area.
    """

    phpp_version = 9  # default
    tfa_override = None  # type: float | None

    def to_dict(self):
        # type: () -> Dict[str, int | str]
        d = {}
        d["phpp_version"] = self.phpp_version
        for k in vars(self).keys():
            attribute = getattr(self, k)
            try:
                d[k] = attribute.value  # -- Try and set the 'value' first
            except AttributeError:
                d[k] = attribute  # -- fallback if that fails for some reason
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, int | str]) -> _PHPPSettingsBase
        new_obj = cls()
        for k in vars(new_obj).keys():
            if k == "tfa_override":
                # -- Added in v1.25.2: older HBJSON has no 'tfa_override' key
                setattr(new_obj, k, _input_dict.get(k, None))
            else:
                setattr(new_obj, k, _input_dict[k])
        return new_obj

    def __copy__(self):
        # type: () -> _PHPPSettingsBase
        new_obj = self.__class__()
        for k in vars(new_obj).keys():
            attribute = getattr(self, k)
            try:
                setattr(new_obj, k, attribute.value)  # -- Try and set the 'value' first
            except AttributeError:
                setattr(new_obj, k, attribute)  # -- fallback if that fails for some reason
        return new_obj

    def duplicate(self):
        # type: () -> _PHPPSettingsBase
        return self.__copy__()


class PHPPSettings10(_PHPPSettingsBase):
    """Settings for PHPP v10.

    Attributes:
        phpp_version (int): The PHPP version number (10).
        building_use_type (EnumProperty): The building use type classification.
        ihg_type (EnumProperty): The internal heat gains calculation type.
        certification_class (EnumProperty): The certification class (Classic, Plus, Premium).
        certification_type (EnumProperty): The certification type (Passive House, EnerPHit, etc.).
        primary_energy_type (EnumProperty): The primary energy evaluation type.
        retrofit_type (EnumProperty): The retrofit category (New Building, Retrofit, Staged Retrofit).
        tfa_override (Optional[float]): Optional override for the treated floor area.
    """

    phpp_version = 10
    building_use_type = EnumProperty("building_use_type", phpp_version)
    ihg_type = EnumProperty("ihg_type", phpp_version)
    certification_class = EnumProperty("certification_class", phpp_version)
    certification_type = EnumProperty("certification_type", phpp_version)
    primary_energy_type = EnumProperty("primary_energy_type", phpp_version)
    retrofit_type = EnumProperty("retrofit_type", phpp_version)

    def __init__(self):
        # -- Setup the enum defaults
        super(PHPPSettings10, self).__init__()
        self.building_use_type = "10-RESIDENTIAL BUILDING: RESIDENTIAL (DEFAULT)"  # type: EnumProperty
        self.ihg_type = "2-STANDARD"  # type: EnumProperty
        self.certification_class = "10-CLASSIC | PER (RENEWABLE)"  # type: EnumProperty
        self.certification_type = "10-PASSIVE HOUSE"  # type: EnumProperty
        self.primary_energy_type = "1-STANDARD"  # type: EnumProperty
        self.retrofit_type = "1-NEW BUILDING"  # type: EnumProperty
        self.tfa_override = None


class PHPPSettings9(_PHPPSettingsBase):
    """Settings for PHPP v9.

    Attributes:
        phpp_version (int): The PHPP version number (9).
        building_category_type (EnumProperty): The building category (Residential or Non-Residential).
        building_use_type (EnumProperty): The building use type classification.
        ihg_type (EnumProperty): The internal heat gains calculation type.
        occupancy_type (EnumProperty): The occupancy type (Standard or User Determined).
        certification_type (EnumProperty): The certification type (Passive House, EnerPHit, etc.).
        certification_class (EnumProperty): The certification class (Classic, Plus, Premium).
        primary_energy_type (EnumProperty): The primary energy evaluation type.
        enerphit_type (EnumProperty): The EnerPHit method (Component or Energy Demand).
        retrofit_type (EnumProperty): The retrofit category (New Building, Retrofit, Step-by-Step Retrofit).
        tfa_override (Optional[float]): Optional override for the treated floor area.
    """

    phpp_version = 9
    building_category_type = EnumProperty("building_category_type", phpp_version)
    building_use_type = EnumProperty("building_use_type", phpp_version)
    ihg_type = EnumProperty("ihg_type", phpp_version)
    occupancy_type = EnumProperty("occupancy_type", phpp_version)
    certification_type = EnumProperty("certification_type", phpp_version)
    certification_class = EnumProperty("certification_class", phpp_version)
    primary_energy_type = EnumProperty("primary_energy_type", phpp_version)
    enerphit_type = EnumProperty("enerphit_type", phpp_version)
    retrofit_type = EnumProperty("retrofit_type", phpp_version)

    def __init__(self):
        # -- Setup the enum defaults
        super(PHPPSettings9, self).__init__()
        self.building_category_type = "1-RESIDENTIAL BUILDING"  # type: EnumProperty
        self.building_use_type = "10-DWELLING"  # type: EnumProperty
        self.ihg_type = "2-Standard"  # type: EnumProperty
        self.occupancy_type = "1-STANDARD (ONLY FOR RESIDENTIAL BUILDINGS)"  # type: EnumProperty
        self.certification_type = "1-PASSIVE HOUSE"  # type: EnumProperty
        self.certification_class = "1-CLASSIC"  # type: EnumProperty
        self.primary_energy_type = "2-PER (RENEWABLE)"  # type: EnumProperty
        self.enerphit_type = "2-ENERGY DEMAND METHOD"  # type: EnumProperty
        self.retrofit_type = "1-NEW BUILDING"  # type: EnumProperty
        self.tfa_override = None


class PhiCertification(_base._Base):
    """PHI PHPP Certification object with Attributes that vary by version (9 | 10).

    Attributes:
        phpp_version (int): The PHPP version number (9 or 10).
        attributes (Union[PHPPSettings9, PHPPSettings10]): Version-specific certification settings.
    """

    # -- The PHPP-9 settings written flat (as '_<name>': {'value': ...}) before v1.3.2
    _LEGACY_FLAT_KEYS = (
        "building_category_type",
        "building_use_type",
        "ihg_type",
        "occupancy_type",
        "certification_type",
        "certification_class",
        "primary_energy_type",
        "enerphit_type",
        "retrofit_type",
    )

    def __init__(self, phpp_version=9):
        # type: (int) -> None
        super(PhiCertification, self).__init__()
        self.phpp_version = phpp_version
        if phpp_version == 10:
            self.attributes = PHPPSettings10()
        elif self.phpp_version == 9:
            self.attributes = PHPPSettings9()
        else:
            msg = "Error: Unknown PHPP Version? Got: '{}'".format(self.phpp_version)
            raise Exception(msg)

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)

    def to_dict(self):
        # type: () -> Dict
        d = {}
        d["phpp_version"] = self.phpp_version
        d["attributes"] = self.attributes.to_dict()
        d["identifier"] = self.identifier
        d["user_data"] = self.user_data
        d["display_name"] = self.display_name
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict) -> PhiCertification
        new_obj = cls()
        if not _input_dict:
            # -- BldgSegment.from_dict passes {} when 'phi_certification' is absent
            return new_obj
        if "attributes" not in _input_dict and any(("_" + k) in _input_dict for k in cls._LEGACY_FLAT_KEYS):
            return cls._from_legacy_flat_dict(_input_dict)

        attr_dict = _input_dict["attributes"]
        new_obj.phpp_version = attr_dict["phpp_version"]  # sets top level phpp_version from .attributes phpp_version
        if new_obj.phpp_version == 10:  # reads rebuilt top level phpp_version
            new_obj.attributes = PHPPSettings10.from_dict(attr_dict)
        else:
            new_obj.attributes = PHPPSettings9.from_dict(attr_dict)

        identifier = _input_dict.get("identifier")
        if identifier is not None:
            new_obj.identifier = identifier
        new_obj.user_data = copy(_input_dict.get("user_data") or {})
        display_name = _input_dict.get("display_name")
        new_obj.display_name = display_name if display_name is not None else new_obj.identifier

        return new_obj

    @classmethod
    def _from_legacy_flat_dict(cls, _input_dict):
        # type: (Dict) -> PhiCertification
        """Build a PHPP-9 certification from the flat dict written before v1.3.2.

        Older HBJSON has no 'attributes' block: each setting is stored at the top
        level as a private key holding a value dict, e.g. '_ihg_type': {'value': '2-STANDARD'}.
        Only PHPP-9 existed then. Settings missing from the dict keep their defaults.
        """
        new_obj = cls(phpp_version=9)
        for k in cls._LEGACY_FLAT_KEYS:
            if ("_" + k) in _input_dict:
                setattr(new_obj.attributes, k, _input_dict["_" + k]["value"])
        return new_obj

    def __copy__(self):
        # type: () -> PhiCertification
        obj = PhiCertification()
        obj.phpp_version = self.phpp_version
        obj.set_base_attrs_from_source(self)
        obj.attributes = self.attributes.duplicate()
        obj.user_data = copy(self.user_data)

        return obj

    def duplicate(self):
        # type: () -> PhiCertification
        return self.__copy__()

    def move(self, moving_vec3D):
        # type: (Vector3D) -> PhiCertification
        """Move the PHI Certification object along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): A Vector3D with the direction and distance to move the object.

        Returns:
        --------
            * PhiCertification: A new duplicated PhiCertification object.
        """
        new_obj = self.duplicate()
        return new_obj

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> PhiCertification
        """Rotate the PHI Certification object by a certain angle around an axis and origin.

        Right hand rule applies:
        If axis has a positive orientation, rotation will be clockwise.
        If axis has a negative orientation, rotation will be counterclockwise.

        Arguments:
        ----------
            * axis_vec3D (Vector3D): A Vector3D axis representing the axis of rotation.
            * angle_degrees (float): An angle for rotation in degrees.
            * origin_pt3D (Point3D): A Point3D for the origin around which the object will be rotated.

        Returns:
        --------
            * PhiCertification: A new duplicated PhiCertification object.
        """
        new_obj = self.duplicate()
        return new_obj

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> PhiCertification
        """Rotate the PHI Certification object counterclockwise in the XY plane by a certain angle.

        Arguments:
        ----------
            * angle_degrees (float): An angle in degrees.
            * origin_pt3D (Point3D): A Point3D for the origin around which the object will be rotated.

        Returns:
        --------
            * PhiCertification: A new duplicated PhiCertification object.
        """
        new_obj = self.duplicate()
        return new_obj

    def reflect(self, plane):
        # type: (Plane) -> PhiCertification
        """Reflect the PHI Certification object across a plane.

        Arguments:
        ----------
            * plane (Plane): A Plane representing the plane across which to reflect.

        Returns:
        --------
            * PhiCertification: A new duplicated PhiCertification object.
        """
        new_obj = self.duplicate()
        return new_obj

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Point3D | None) -> PhiCertification
        """Scale the PHI Certification object by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): A number representing how much the object should be scaled.
            * origin_pt3D (Optional[Point3D]): A Point3D representing the origin from which to scale.
                If None, it will be scaled from the World origin (0, 0, 0).

        Returns:
        --------
            * PhiCertification: A new duplicated PhiCertification object.
        """
        new_obj = self.duplicate()
        if new_obj.attributes.tfa_override is not None:
            new_obj.attributes.tfa_override = new_obj.attributes.tfa_override * scale_factor
        return new_obj
