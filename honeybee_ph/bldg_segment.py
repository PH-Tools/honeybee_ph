# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Building 'Segment' Level Data Attributes"""

import uuid
import warnings
from copy import copy, deepcopy

try:
    from typing import Any, Dict, Iterable, List, Tuple, Union
except ImportError:
    pass  # Python2.7

try:
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee_ph import _base, phi, phius, site
    from honeybee_ph_standards.sourcefactors import factors
    from honeybee_ph_utils import enumerables
    from honeybee_ph_utils.read_only import is_read_only, make_read_only
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))


## --------------------------------------------------------------------------------------
## -- Enums


class PhVentilationSummerBypassMode(enumerables.CustomEnum):
    """Summer heat-recovery mode for the ventilation system.

    Values:
        1-None: No summer heat recovery.
        2-Temperature Controlled: Heat recovery with temperature-controlled bypass.
        3-Enthalpy Controlled: Heat recovery with enthalpy-controlled bypass.
        4-Always: Heat recovery always on in summer.
    """

    allowed = ["1-None", "2-Temperature Controlled", "3-Enthalpy Controlled", "4-Always"]

    def __init__(self, _value=1):
        # type: (Union[str, int]) -> None
        super(PhVentilationSummerBypassMode, self).__init__(_value)


class PhWindExposureType(enumerables.CustomEnum):
    """Wind exposure classification for infiltration calculations.

    Values:
        1-SEVERAL_SIDES_EXPOSED_NO_SCREENING: Multiple exposed sides, no screening.
        2-SEVERAL_SIDES_EXPOSED_MODERATE_SCREENING: Multiple exposed sides, moderate screening.
        3-SEVERAL_SIDES_EXPOSED_HIGH_SCREENING: Multiple exposed sides, high screening.
        4-ONE_SIDE_EXPOSED_NO_SCREENING: One exposed side, no screening.
        5-ONE_SIDE_EXPOSED_MODERATE_SCREENING: One exposed side, moderate screening.
        6-USER_DEFINED: User-defined wind exposure coefficient.
        7-ONE_SIDE_EXPOSED_HIGH_SCREENING: One exposed side, high screening.
    """

    allowed = [
        "1-SEVERAL_SIDES_EXPOSED_NO_SCREENING",
        "2-SEVERAL_SIDES_EXPOSED_MODERATE_SCREENING",
        "3-SEVERAL_SIDES_EXPOSED_HIGH_SCREENING",
        "4-ONE_SIDE_EXPOSED_NO_SCREENING",
        "5-ONE_SIDE_EXPOSED_MODERATE_SCREENING",
        "6-USER_DEFINED",
        "7-ONE_SIDE_EXPOSED_HIGH_SCREENING",
    ]

    def __init__(self, _value=1):
        # type: (Union[str, int]) -> None
        super(PhWindExposureType, self).__init__(_value)


class PhSummerVentilationExtractSystemControl(enumerables.CustomEnum):
    """Control mode for summer nighttime extract ventilation system.

    Values:
        1-TEMPERATURE_CONTROLLED: Controlled by temperature setpoint.
        2-HUMIDITY_CONTROLLED: Controlled by humidity setpoint.
    """

    allowed = [
        "1-TEMPERATURE_CONTROLLED",
        "2-HUMIDITY_CONTROLLED",
    ]

    def __init__(self, _value=1):
        # type: (Union[str, int]) -> None
        super(PhSummerVentilationExtractSystemControl, self).__init__(_value)


## --------------------------------------------------------------------------------------
## -- Data Classes


class SummerVentilation(_base._Base):
    """Summer ventilation settings for a building segment.

    Controls heat-recovery mode, daytime/nighttime extract ventilation, and
    window ventilation parameters used in overheating calculations.

    Attributes:
        ventilation_system_ach (Optional[float]): Ventilation system air change rate.
        summer_bypass_mode (PhVentilationSummerBypassMode): Summer heat-recovery mode.
            Default: "4-Always".
        daytime_extract_system_ach (float): Daytime extract system ACH.
        daytime_extract_system_fan_power_wh_m3 (float): Daytime extract fan specific
            power in Wh/m3.
        daytime_window_ach (float): Daytime window ventilation ACH.
        nighttime_extract_system_ach (float): Nighttime extract system ACH.
        nighttime_extract_system_fan_power_wh_m3 (float): Nighttime extract fan
            specific power in Wh/m3.
        nighttime_extract_system_heat_fraction (float): Nighttime extract heat
            recovery fraction.
        nighttime_extract_system_control (PhSummerVentilationExtractSystemControl):
            Nighttime extract system control mode. Default: "1-TEMPERATURE_CONTROLLED".
        nighttime_window_ach (float): Nighttime window ventilation ACH.
        nighttime_minimum_indoor_temp_C (float): Minimum indoor temperature for
            nighttime ventilation in degrees Celsius.
    """

    def __init__(
        self,
        _ventilation_system_ach=None,
        _ventilation_system_summer_bypass_mode="4-Always",
        _daytime_extract_system_ach=0.0,
        _daytime_extract_system_fan_power_wh_m3=0.0,
        _daytime_window_ach=0.0,
        _nighttime_extract_system_ach=0.0,
        _nighttime_extract_system_fan_power_wh_m3=0.0,
        _nighttime_extract_system_heat_fraction=0.0,
        _nighttime_extract_system_control="1-TEMPERATURE_CONTROLLED",
        _nighttime_window_ach=0.0,
        _nighttime_minimum_indoor_temp_C=0.0,
    ):
        # type: (float | None, int | str, float, float, float, float, float, float, int | str, float, float) -> None
        super(SummerVentilation, self).__init__()
        self.ventilation_system_ach = _ventilation_system_ach
        self.summer_bypass_mode = PhVentilationSummerBypassMode(_ventilation_system_summer_bypass_mode)
        self.daytime_extract_system_ach = _daytime_extract_system_ach
        self.daytime_extract_system_fan_power_wh_m3 = _daytime_extract_system_fan_power_wh_m3
        self.daytime_window_ach = _daytime_window_ach
        self.nighttime_extract_system_ach = _nighttime_extract_system_ach
        self.nighttime_extract_system_fan_power_wh_m3 = _nighttime_extract_system_fan_power_wh_m3
        self.nighttime_extract_system_heat_fraction = _nighttime_extract_system_heat_fraction
        self.nighttime_extract_system_control = PhSummerVentilationExtractSystemControl(
            _nighttime_extract_system_control
        )
        self.nighttime_window_ach = _nighttime_window_ach
        self.nighttime_minimum_indoor_temp_C = _nighttime_minimum_indoor_temp_C

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}

        d["identifier"] = self.identifier
        d["user_data"] = copy(self.user_data)
        d["display_name"] = self.display_name
        d["summer_bypass_mode"] = self.summer_bypass_mode.to_dict()
        d["ventilation_system_ach"] = self.ventilation_system_ach
        d["daytime_extract_system_ach"] = self.daytime_extract_system_ach
        d["daytime_extract_system_fan_power_wh_m3"] = self.daytime_extract_system_fan_power_wh_m3
        d["daytime_window_ach"] = self.daytime_window_ach
        d["nighttime_extract_system_ach"] = self.nighttime_extract_system_ach
        d["nighttime_extract_system_fan_power_wh_m3"] = self.nighttime_extract_system_fan_power_wh_m3
        d["nighttime_extract_system_heat_fraction"] = self.nighttime_extract_system_heat_fraction
        d["nighttime_extract_system_control"] = self.nighttime_extract_system_control.to_dict()
        d["nighttime_window_ach"] = self.nighttime_window_ach
        d["nighttime_minimum_indoor_temp_C"] = self.nighttime_minimum_indoor_temp_C

        return d

    @classmethod
    def from_dict(cls, _dict):
        # type: (Dict[str, Any]) -> SummerVentilation
        obj = cls()

        obj.set_base_attrs_from_dict(_dict)
        obj.ventilation_system_ach = _dict.get("ventilation_system_ach")
        obj.summer_bypass_mode = PhVentilationSummerBypassMode.from_dict(_dict.get("summer_bypass_mode", "4-Always"))
        obj.daytime_extract_system_ach = _dict.get("daytime_extract_system_ach")
        obj.daytime_extract_system_fan_power_wh_m3 = _dict.get("daytime_extract_system_fan_power_wh_m3")
        obj.daytime_window_ach = _dict.get("daytime_window_ach")
        obj.nighttime_extract_system_ach = _dict.get("nighttime_extract_system_ach")
        obj.nighttime_extract_system_fan_power_wh_m3 = _dict.get("nighttime_extract_system_fan_power_wh_m3")
        obj.nighttime_extract_system_heat_fraction = _dict.get("nighttime_extract_system_heat_fraction")
        obj.nighttime_extract_system_control = PhSummerVentilationExtractSystemControl.from_dict(
            _dict.get("nighttime_extract_system_control", {"value": "1-TEMPERATURE_CONTROLLED"})
        )
        obj.nighttime_window_ach = _dict.get("nighttime_window_ach")
        obj.nighttime_minimum_indoor_temp_C = _dict.get("nighttime_minimum_indoor_temp_C")

        return obj

    def __copy__(self):
        # type: () -> SummerVentilation
        obj = SummerVentilation()
        obj.set_base_attrs_from_source(self)
        obj.summer_bypass_mode = PhVentilationSummerBypassMode(self.summer_bypass_mode.value)
        obj.ventilation_system_ach = self.ventilation_system_ach
        obj.daytime_extract_system_ach = self.daytime_extract_system_ach
        obj.daytime_extract_system_fan_power_wh_m3 = self.daytime_extract_system_fan_power_wh_m3
        obj.daytime_window_ach = self.daytime_window_ach
        obj.nighttime_extract_system_ach = self.nighttime_extract_system_ach
        obj.nighttime_extract_system_fan_power_wh_m3 = self.nighttime_extract_system_fan_power_wh_m3
        obj.nighttime_extract_system_heat_fraction = self.nighttime_extract_system_heat_fraction
        obj.nighttime_extract_system_control = PhSummerVentilationExtractSystemControl(
            self.nighttime_extract_system_control.value
        )
        obj.nighttime_window_ach = self.nighttime_window_ach
        obj.nighttime_minimum_indoor_temp_C = self.nighttime_minimum_indoor_temp_C

        return obj

    def duplicate(self):
        # type: () -> SummerVentilation
        return self.__copy__()


class SetPoints(_base._Base):
    """Heating and cooling temperature setpoints for a building segment.

    Attributes:
        winter (float): Winter heating setpoint in degrees Celsius. Default: 20.0.
        summer (float): Summer cooling setpoint in degrees Celsius. Default: 25.0.
        mechanical_cooling (bool): Whether the building has mechanical cooling. Default: False.
    """

    def __init__(self):
        super(SetPoints, self).__init__()
        self.winter = 20.0
        self.summer = 25.0
        self.mechanical_cooling = False

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}

        d["winter"] = self.winter
        d["summer"] = self.summer
        d["mechanical_cooling"] = self.mechanical_cooling
        d["identifier"] = self.identifier
        d["user_data"] = copy(self.user_data)
        d["display_name"] = self.display_name

        return d

    @classmethod
    def from_dict(cls, _dict):
        # type: (Dict[str, Any]) -> SetPoints
        obj = cls()

        obj.winter = _dict.get("winter", 20.0)
        obj.summer = _dict.get("summer", 25.0)
        obj.mechanical_cooling = _dict.get("mechanical_cooling", False)
        obj.set_base_attrs_from_dict(_dict)

        return obj

    def __copy__(self):
        # type: () -> SetPoints
        obj = SetPoints()
        obj.set_base_attrs_from_source(self)
        obj.winter = self.winter
        obj.summer = self.summer
        obj.mechanical_cooling = self.mechanical_cooling

        return obj

    def duplicate(self):
        # type: () -> SetPoints
        return self.__copy__()

    def __eq__(self, other):
        # type: (Any) -> bool
        # -- Compares the setpoint values only. The base-attrs (identifier,
        # -- display_name, user_data) are deliberately ignored.
        if not isinstance(other, SetPoints):
            return False
        return (
            self.winter == other.winter
            and self.summer == other.summer
            and self.mechanical_cooling == other.mechanical_cooling
        )

    def __ne__(self, other):
        # type: (Any) -> bool
        # -- Python-2 (IronPython) does not derive '__ne__' from '__eq__'
        return not self.__eq__(other)

    def __hash__(self):
        # type: () -> int
        return hash((self.winter, self.summer, self.mechanical_cooling))


## --------------------------------------------------------------------------------------
## -- Building Segment Class


class SegmentThermalBridgesRemovedError(Exception):
    """Raised by the removed BldgSegment Thermal Bridge API.

    Deliberately not an AttributeError, so that CPython's hasattr() and getattr()
    with a default cannot hide the change and report zero Thermal Bridges.
    """

    MESSAGE = (
        "Building Segments no longer hold Thermal Bridges. Thermal Bridges are "
        "assigned to HB Rooms. Read one HB Room's runs with room.properties.ph.thermal_bridges, a group's "
        "with ThermalBridgeCollection.for_rooms(rooms), or a whole Model's with "
        "model.properties.ph.thermal_bridges. Add runs with "
        "ph.thermal_bridges = ph.thermal_bridges.with_added(runs)."
    )

    def __init__(self):
        super(SegmentThermalBridgesRemovedError, self).__init__(self.MESSAGE)


READ_ONLY_MESSAGE = (
    "This Building Segment is shared by HB Rooms, so it and everything it holds are read-only. "
    "To change it, edit a copy and assign the copy to every HB Room of the group: "
    "seg = room.properties.ph.ph_bldg_segment.duplicate(), change seg, then "
    "room.properties.ph.ph_bldg_segment = seg for each HB Room. The copy keeps the identifier, "
    "so the HB Rooms stay one Building Segment. A separate assessment needs a new BldgSegment()."
)


class BldgSegment(_base._Base):
    """A building segment representing one thermally distinct zone for PH certification.

    Contains site/climate data, certification settings, setpoints and summer ventilation parameters. Typically one per building, but multi-zone
    models may have several.

    Attributes:
        num_floor_levels (int): Total number of full-height floors. Default: 1.
        num_dwelling_units (int): Number of dwelling units. Default: 1.
        site (Site): Climate and location data for this segment.
        source_energy_factors (FactorCollection): Source energy conversion factors.
        co2e_factors (FactorCollection): CO2-equivalent emission factors.
        phius_certification (PhiusCertification): Phius certification settings.
        phi_certification (PhiCertification): PHI certification settings.
        set_points (SetPoints): Heating/cooling temperature setpoints.
        mech_room_temp (float): Mechanical room temperature in degrees Celsius.
            Default: 20.0.
        non_combustible_materials (bool): True if non-combustible construction.
            Default: False.
        wind_exposure_type (PhWindExposureType): Wind exposure classification.
        summer_ventilation (SummerVentilation): Summer ventilation parameters.
        is_certified (bool): True if the segment is in certification scope (default),
            False if it is a conditioned non-certified neighboring segment intended
            to contribute only shading and a same-conditions boundary (Case/Variant
            omission in export depends on PH-Tools/PHX#257).

    An HB Room holds a read-only Building Segment (see as_read_only), which any
    number of HB Rooms share. The identifier names the group: every HB Room with
    the same identifier is one Building Segment, one PH Case. duplicate() returns
    an editable copy that keeps the identifier.
    """

    def __init__(self):
        super(BldgSegment, self).__init__()
        self.display_name = "Unnamed_Bldg_Segment"
        self.num_floor_levels = 1
        self.num_dwelling_units = 1
        self.site = site.Site()
        self.source_energy_factors = factors.FactorCollection("Source_Energy")
        self.co2e_factors = factors.FactorCollection("CO2")
        self.phius_certification = phius.PhiusCertification()
        self.phi_certification = phi.PhiCertification()
        self.set_points = SetPoints()
        self.mech_room_temp = 20.0
        self.non_combustible_materials = False
        self.wind_exposure_type = PhWindExposureType("1-SEVERAL_SIDES_EXPOSED_NO_SCREENING")
        self.summer_ventilation = SummerVentilation()
        self.is_certified = True  # type: bool

    @property
    def is_certified(self):
        # type: () -> bool
        """True if the segment is in certification scope. Setting None (a missing legacy value) means True."""
        return self._is_certified

    @is_certified.setter
    def is_certified(self, value):
        # type: (bool | None) -> None
        self._is_certified = True if value is None else bool(value)

    @property
    def is_read_only(self):
        # type: () -> bool
        """True for a Building Segment held by HB Rooms. duplicate() returns an editable copy."""
        return is_read_only(self)

    def as_read_only(self):
        # type: () -> BldgSegment
        """Return a read-only Building Segment that HB Rooms can share: this one if it already is, else a copy.

        The copy keeps the identifier and shares nothing with this segment, which stays editable.
        """
        if self.is_read_only:
            return self
        # -- A deep copy, so nothing the caller holds (even an extra attribute) is frozen or shared.
        return make_read_only(deepcopy(self), READ_ONLY_MESSAGE)

    def has_same_configuration(self, other):
        # type: (BldgSegment) -> bool
        """True if the two Building Segments have the same identifier and the same durable content.

        The identifiers of nested objects (Site, factors, set points, ...) are ignored: nothing
        refers to them, older files omit them, and each load of such a file creates new ones.
        """
        if self is other:
            return True
        return _durable(self.to_dict()) == _durable(other.to_dict())

    @property
    def summer_hrv_bypass_mode(self):
        ## Provide user-warning to use the new `summer_ventilation` attribute instead of the old `summer_hrv_bypass_mode` attribute"""
        warnings.warn(
            "The summer_hrv_bypass_mode attribute is now part of the summer_ventilation attribute. Please use the summer_ventilation attribute instead.",
            DeprecationWarning,
        )
        return self.summer_ventilation.summer_bypass_mode

    @summer_hrv_bypass_mode.setter
    def summer_hrv_bypass_mode(self, value):
        # type: (Union[str, int, PhVentilationSummerBypassMode]) -> None
        ## Provide user-warning to use the new `summer_ventilation` attribute instead of the old `summer_hrv_bypass_mode` attribute
        warnings.warn(
            "The summer_hrv_bypass_mode attribute is now part of the summer_ventilation attribute. Please use the summer_ventilation attribute instead.",
            DeprecationWarning,
        )
        if isinstance(value, PhVentilationSummerBypassMode):
            self.summer_ventilation.summer_bypass_mode = value
        else:
            self.summer_ventilation.summer_bypass_mode = PhVentilationSummerBypassMode(value)

    @property
    def thermal_bridges(self):
        """Removed. Raises SegmentThermalBridgesRemovedError naming the HB Room API."""
        raise SegmentThermalBridgesRemovedError()

    @thermal_bridges.setter
    def thermal_bridges(self, value):
        raise SegmentThermalBridgesRemovedError()

    def add_new_thermal_bridge(self, tb):
        """Removed. Raises SegmentThermalBridgesRemovedError naming the HB Room API."""
        raise SegmentThermalBridgesRemovedError()

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}

        d["identifier"] = self.identifier
        d["user_data"] = copy(self.user_data)
        d["display_name"] = self.display_name
        d["name"] = self.display_name
        d["num_floor_levels"] = self.num_floor_levels
        d["num_dwelling_units"] = self.num_dwelling_units
        d["site"] = self.site.to_dict()
        d["source_energy_factors"] = self.source_energy_factors.to_dict()
        d["co2e_factors"] = self.co2e_factors.to_dict()
        d["phius_certification"] = self.phius_certification.to_dict()
        d["phi_certification"] = self.phi_certification.to_dict()
        d["set_points"] = self.set_points.to_dict()
        d["mech_room_temp"] = self.mech_room_temp
        d["non_combustible_materials"] = self.non_combustible_materials
        d["summer_ventilation"] = self.summer_ventilation.to_dict()
        d["wind_exposure_type"] = self.wind_exposure_type.to_dict()
        d["is_certified"] = self.is_certified
        return d

    @classmethod
    def from_dict(cls, _dict):
        # type: (Dict[str, Any]) -> BldgSegment
        obj = cls()

        obj.set_base_attrs_from_dict(_dict, display_name_key="name")
        obj.num_floor_levels = _dict.get("num_floor_levels")
        obj.num_dwelling_units = _dict.get("num_dwelling_units")
        obj.site = site.Site.from_dict(_dict.get("site", {}))
        source_energy_factors_dict = _dict.get("source_energy_factors")
        if source_energy_factors_dict:
            obj.source_energy_factors = factors.FactorCollection.from_dict(source_energy_factors_dict)
        co2e_factors_dict = _dict.get("co2e_factors")
        if co2e_factors_dict:
            obj.co2e_factors = factors.FactorCollection.from_dict(co2e_factors_dict)
        obj.phius_certification = phius.PhiusCertification.from_dict(_dict.get("phius_certification", {}))
        obj.phi_certification = phi.PhiCertification.from_dict(_dict.get("phi_certification", {}))
        obj.set_points = SetPoints.from_dict(_dict.get("set_points", {}))
        obj.mech_room_temp = _dict.get("mech_room_temp", obj.mech_room_temp)
        obj.non_combustible_materials = _dict.get("non_combustible_materials", False)
        # -- v1 'thermal_bridges' are read by the HB Room and HB Model loaders, not here.
        # Support both new and old serialization formats
        if "summer_ventilation" in _dict:
            obj.summer_ventilation = SummerVentilation.from_dict(_dict["summer_ventilation"])
        elif "summer_hrv_bypass_mode" in _dict:
            obj.summer_ventilation.summer_bypass_mode = PhVentilationSummerBypassMode.from_dict(_dict["summer_hrv_bypass_mode"])  # type: ignore
        obj.wind_exposure_type = PhWindExposureType.from_dict(_dict.get("wind_exposure_type", {}))
        obj.is_certified = _dict.get("is_certified", True)

        return obj

    def __copy__(self):
        # type () -> BldgSegment
        new_obj = BldgSegment()
        new_obj.set_base_attrs_from_source(self)
        new_obj.num_floor_levels = self.num_floor_levels
        new_obj.num_dwelling_units = self.num_dwelling_units
        new_obj.site = self.site.duplicate()
        new_obj.source_energy_factors = self.source_energy_factors.duplicate()
        new_obj.co2e_factors = self.co2e_factors.duplicate()
        new_obj.phius_certification = self.phius_certification.duplicate()
        new_obj.phi_certification = self.phi_certification.duplicate()
        new_obj.set_points = self.set_points.duplicate()
        new_obj.mech_room_temp = self.mech_room_temp
        new_obj.non_combustible_materials = self.non_combustible_materials
        new_obj.summer_ventilation = self.summer_ventilation.duplicate()
        new_obj.wind_exposure_type = PhWindExposureType(self.wind_exposure_type.value)
        new_obj.is_certified = self.is_certified
        return new_obj

    def duplicate(self):
        # type () -> BldgSegment
        """Return an editable copy with the same identifier. A copy of a read-only segment shares nothing with it."""
        if self.is_read_only:
            return deepcopy(self)
        return self.__copy__()

    def move(self, moving_vec3D):
        # type: (Vector3D) -> BldgSegment
        """Move the BldgSegment along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance to move.

        Returns:
        --------
            * BldgSegment: A new BldgSegment with the move applied.
        """
        new_seg = self.duplicate()
        new_seg.phius_certification = new_seg.phius_certification.move(moving_vec3D)
        new_seg.phi_certification = new_seg.phi_certification.move(moving_vec3D)
        return new_seg

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> BldgSegment
        """Rotate the BldgSegment by a certain angle around an axis and origin.

        Right hand rule applies:
        If axis_vec3D has a positive orientation, rotation will be clockwise.
        If axis_vec3D has a negative orientation, rotation will be counterclockwise.

        Arguments:
        ----------
            * axis_vec3D (Vector3D): The axis of rotation.
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * BldgSegment: A new BldgSegment with the rotation applied.
        """
        new_seg = self.duplicate()
        new_seg.phius_certification = new_seg.phius_certification.rotate(axis_vec3D, angle_degrees, origin_pt3D)
        new_seg.phi_certification = new_seg.phi_certification.rotate(axis_vec3D, angle_degrees, origin_pt3D)
        return new_seg

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> BldgSegment
        """Rotate the BldgSegment counterclockwise in the XY plane by a certain angle.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * BldgSegment: A new BldgSegment with the rotation applied.
        """
        new_seg = self.duplicate()
        new_seg.phius_certification = new_seg.phius_certification.rotate_xy(angle_degrees, origin_pt3D)
        new_seg.phi_certification = new_seg.phi_certification.rotate_xy(angle_degrees, origin_pt3D)
        return new_seg

    def reflect(self, plane):
        # type: (Plane) -> BldgSegment
        """Reflect the BldgSegment across a plane.

        Arguments:
        ----------
            * plane (Plane): The plane across which to reflect.

        Returns:
        --------
            * BldgSegment: A new BldgSegment with the reflection applied.
        """
        new_seg = self.duplicate()
        new_seg.phius_certification = new_seg.phius_certification.reflect(plane)
        new_seg.phi_certification = new_seg.phi_certification.reflect(plane)
        return new_seg

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Point3D | None) -> BldgSegment
        """Scale the BldgSegment by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): The scaling factor.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, scales from the World origin (0, 0, 0).

        Returns:
        --------
            * BldgSegment: A new BldgSegment with the scaling applied.
        """
        new_seg = self.duplicate()
        new_seg.phius_certification = new_seg.phius_certification.scale(scale_factor, origin_pt3D)
        new_seg.phi_certification = new_seg.phi_certification.scale(scale_factor, origin_pt3D)

        return new_seg


## --------------------------------------------------------------------------------------
## -- Membership


# -- Free-form JSON the user or a converter wrote: compared exactly as written.
_OPAQUE_KEYS = ("user_data", "assumptions")


def _is_generated(_identifier):
    # type: (Any) -> bool
    """True for a UUID, which Honeybee-PH generates when a file gives no identifier."""
    try:
        uuid.UUID(str(_identifier))
        return True
    except ValueError:
        return False


def _durable(_value, _top=True):
    # type: (Any, bool) -> Any
    """Return a Building Segment dict without the identifiers of its nested Honeybee-PH objects.

    A nested Honeybee-PH object's dict is recognized by its 'user_data' key. Free-form
    data ('user_data', climate 'assumptions') is kept exactly as written.
    """
    if isinstance(_value, dict):
        d = dict((k, v if k in _OPAQUE_KEYS else _durable(v, False)) for k, v in _value.items())
        if not _top and "user_data" in d and "identifier" in d:
            child_id = d.pop("identifier")
            if "display_name" in d and d["display_name"] == child_id and _is_generated(child_id):
                del d["display_name"]  # -- A name that only repeats the generated identifier
        return d
    if isinstance(_value, (list, tuple)):
        return [_durable(v, False) for v in _value]
    return _value


def new_read_only_bldg_segment(_segment=None):
    # type: (BldgSegment | None) -> BldgSegment
    """Make a newly created Building Segment read-only in place, without copying it.

    Only for a segment nothing else refers to, such as a default or one just read from a dict.
    """
    return make_read_only(_segment or BldgSegment(), READ_ONLY_MESSAGE)


def group_hb_rooms_by_bldg_segment(_hb_rooms):
    # type: (Iterable[Any]) -> List[Tuple[BldgSegment, List[Any]]]
    """Return each Building Segment of the HB Rooms with its HB Rooms, in the order the HB Rooms first use them.

    HB Rooms without Honeybee-PH properties are skipped. Raise ValueError if two
    different Building Segments share an identifier, before either is chosen.

    Arguments:
    ----------
        * _hb_rooms (Iterable[room.Room]): The HB Rooms, in Model order.

    Returns:
    --------
        * List[Tuple[BldgSegment, List[room.Room]]]: One entry per Building Segment identifier.
    """
    groups = {}  # type: Dict[str, Tuple[BldgSegment, List[Any]]]
    order = []  # type: List[str]
    for hb_room in _hb_rooms:
        room_ph = getattr(hb_room.properties, "ph", None)
        if room_ph is None:
            continue
        segment = room_ph.ph_bldg_segment
        group = groups.get(segment.identifier)
        if group is None:
            if not segment.identifier:
                raise ValueError(
                    "HB Room '{}' has a Building Segment without an identifier.".format(hb_room.display_name)
                )
            groups[segment.identifier] = (segment, [hb_room])
            order.append(segment.identifier)
            continue
        first, rooms = group
        if not first.has_same_configuration(segment):
            raise ValueError(
                "Two different Building Segments share the identifier '{}': '{}' on HB Room '{}' and "
                "'{}' on HB Room '{}'. Recompute every branch that carries this Building Segment, or give "
                "a separate assessment its own new Building Segment.".format(
                    segment.identifier,
                    first.display_name,
                    rooms[0].display_name,
                    segment.display_name,
                    hb_room.display_name,
                )
            )
        rooms.append(hb_room)
    return [groups[k] for k in order]
