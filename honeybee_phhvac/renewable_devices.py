# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Honeybee-PH-HVAC-Equipment: Renewable Energy Devices."""

import sys
from copy import deepcopy

try:
    from typing import Any, Dict, Iterable, List, Optional, Tuple
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee_phhvac import _base, _shared_systems
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_phhvac:\n\t{}".format(e))

try:
    from honeybee_ph_utils.identifiers import derived_id
    from honeybee_ph_utils.read_only import ReadOnlyError, is_read_only, make_read_only
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


READ_ONLY_MESSAGE = (
    "This Renewable Energy Device is read-only: the HB Rooms it serves share it. To change it, edit a "
    "copy and assign it to each of those HB Rooms in its place: dev = device.duplicate(); (edit dev); "
    "ph_hvac.remove_renewable_device(device); ph_hvac.add_renewable_device(dev). A separate array "
    "needs a new device with its own identifier."
)


class UnknownPhRenewableEnergyTypeError(Exception):
    """Raised when an unrecognized renewable energy device type is encountered.

    Attributes:
        msg (str): Formatted error message describing the unknown type and valid options.
    """

    def __init__(self, _heater_types, _received_type):
        # type: (list[str], str) -> None
        self.msg = 'Error: Unknown HBPH-Heating-SubSystem type? Got: "{}" but only types: {} are allowed?'.format(
            _received_type, _heater_types
        )
        super(UnknownPhRenewableEnergyTypeError, self).__init__(self.msg)


class PhRenewableEnergyDevice(_base._PhHVACBase):
    """Base class for all HBPH Renewable Energy Systems (PV, etc).

    Attributes:
        device_typename (str): Class name string identifying the device type for serialization.
        percent_coverage (float): Fraction of energy demand covered by this device (0.0-1.0).
    """

    def __init__(self):
        super(PhRenewableEnergyDevice, self).__init__()
        self.device_typename = self.__class__.__name__
        self.percent_coverage = 1.0

    def to_dict(self):
        # type: () -> dict
        d = super(PhRenewableEnergyDevice, self).to_dict()
        d["device_typename"] = self.device_typename
        d["percent_coverage"] = self.percent_coverage
        return d

    def base_attrs_from_dict(self, _input_dict):
        # type: (PhRenewableEnergyDevice, dict) -> PhRenewableEnergyDevice
        self.identifier = _input_dict["identifier"]
        self.display_name = _input_dict["display_name"]
        self.user_data = _input_dict["user_data"]
        self.device_typename = _input_dict["device_typename"]
        self.percent_coverage = _input_dict["percent_coverage"]
        return self

    def check_dict_type(self, _input_dict):
        # type: (dict) -> None
        """Check that the input dict type is correct for the Heating System being constructed.

        Arguments:
        ----------
            * _input_dict (dict): The dictionary to validate.

        Returns:
        --------
            * None
        """
        device_type = _input_dict["device_typename"]
        msg = "Error creating Heating System from dict. Expected '{}' but got '{}'".format(
            self.__class__.__name__, device_type
        )
        assert device_type == str(self.__class__.__name__), msg
        return None

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict) -> PhRenewableEnergyDevice
        raise NotImplementedError("Error: from_dict() called on BaseClass.")

    def __lt__(self, other):
        # type: (PhRenewableEnergyDevice) -> bool
        return self.identifier < other.identifier

    def move(self, moving_vec3D):
        """Move the device's elements along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): A Vector3D with the direction and distance to move the ray.

        Returns:
        --------
            * None
        """
        pass

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        """Rotate the device's elements by a certain angle around an axis and origin point.

        Right hand rule applies:
        If axis_vec3D has a positive orientation, rotation will be clockwise.
        If axis_vec3D has a negative orientation, rotation will be counterclockwise.

        Arguments:
        ----------
            * axis_vec3D (Vector3D): A Vector3D representing the axis of rotation.
            * angle_degrees (float): An angle for rotation in degrees.
            * origin_pt3D (Point3D): A Point3D for the origin around which the object will be rotated.

        Returns:
        --------
            * None
        """
        pass

    def rotate_xy(self, angle_degrees, origin_pt3D):
        """Rotate the device's elements counterclockwise in the XY plane by a certain angle.

        Arguments:
        ----------
            * angle_degrees (float): An angle in degrees.
            * origin_pt3D (Point3D): A Point3D for the origin around which the object will be rotated.

        Returns:
        --------
            * None
        """
        pass

    def reflect(self, normal_vec3D, origin_pt3D):
        """Reflect the device's elements across a plane with the input normal vector and origin.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): A normalized Vector3D representing the normal vector for the
                plane across which the element will be reflected.
            * origin_pt3D (Point3D): A Point3D representing the origin from which to reflect.

        Returns:
        --------
            * None
        """
        pass

    def scale(self, scale_factor, origin_pt3D=None):
        """Scale the device's elements by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): A number representing how much the element should be scaled.
            * origin_pt3D (Optional[Point3D]): A Point3D representing the origin from which to scale.
                If None, it will be scaled from the World origin (0, 0, 0).

        Returns:
        --------
            * None
        """
        pass

    def __copy__(self):
        # type: () -> PhPhotovoltaicDevice
        raise NotImplementedError("Error: __copy__() called on BaseClass.")

    def duplicate(self):
        # type: () -> PhPhotovoltaicDevice
        raise NotImplementedError("Error: duplicate() called on BaseClass.")

    @property
    def is_read_only(self):
        # type: () -> bool
        """True for a device held by HB Rooms. duplicate() returns an editable copy."""
        return is_read_only(self)

    def as_read_only(self):
        # type: () -> PhRenewableEnergyDevice
        """Return a read-only device that HB Rooms can share: this one if it already is, else a copy.

        The copy keeps the identifier and shares nothing with this device, which stays editable.
        """
        if self.is_read_only:
            return self
        return make_read_only(deepcopy(self), READ_ONLY_MESSAGE)

    def durable_dict(self):
        # type: () -> Dict[str, Any]
        """The device's dict: what identity compares."""
        return self.to_dict()

    def has_same_configuration(self, other):
        # type: (PhRenewableEnergyDevice) -> bool
        """True if the two devices are the same installation: same type, identifier and settings."""
        if self is other:
            return True
        return type(self) is type(other) and self.durable_dict() == other.durable_dict()

    def prefixed(self, prefix):
        # type: (str) -> PhRenewableEnergyDevice
        """Return a new physical installation copied from this one, its identifier derived from the prefix.

        HB Rooms copied with the same prefix derive the same identifier, so a device shared
        before the copy stays shared after it. A blank prefix returns this device: the copy
        is the same installation (a design option, or a label).

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Rooms.

        Returns:
        --------
            * PhRenewableEnergyDevice: The new, editable device, or this one for a blank prefix.
        """
        if not isinstance(prefix, _TEXT):
            raise TypeError("Expected a text prefix for a Renewable Energy Device. Got: {!r}.".format(prefix))
        if not prefix.strip():
            return self
        new_obj = self.duplicate()
        new_obj.identifier = derived_id("renewable_device", prefix, self.identifier)
        return new_obj


# -----------------------------------------------------------------------------
# Renewable Energy Device Types


class PhPhotovoltaicDevice(PhRenewableEnergyDevice):
    """Photovoltaic (PV) renewable energy device.

    Attributes:
        photovoltaic_renewable_energy (float): Annual PV renewable energy production (kWh/yr).
        array_size (float): Total PV array capacity (kW).
        utilization_factor (float): Fraction of generated energy that is utilized (0.0-1.0).
        location_type (Optional[int]): Where the array is, by METr's option number: 1 on-site,
            2 off-site. None (the default) leaves the choice to the exporter.
        onsite_utilization_type (Optional[int]): How the utilization of an on-site array is found,
            by METr's option number: 1 user defined, 2 PV utilization calculator. None (the
            default) leaves the choice to the exporter.
        offsite_utilization_type (Optional[int]): The kind of off-site array, by METr's option
            number: 1 directly owned off-site, 2 community, 3 virtual power purchase agreement,
            4 renewable energy certificates (RECs). None (the default) leaves the choice to the
            exporter.
    """

    def __init__(self):
        super(PhPhotovoltaicDevice, self).__init__()
        self.photovoltaic_renewable_energy = 0.0
        self.array_size = 0.0
        self.utilization_factor = 1.0
        self.location_type = None  # type: Optional[int]
        self.onsite_utilization_type = None  # type: Optional[int]
        self.offsite_utilization_type = None  # type: Optional[int]

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = super(PhPhotovoltaicDevice, self).to_dict()
        d["photovoltaic_renewable_energy"] = self.photovoltaic_renewable_energy
        d["array_size"] = self.array_size
        d["utilization_factor"] = self.utilization_factor
        d["location_type"] = self.location_type
        d["onsite_utilization_type"] = self.onsite_utilization_type
        d["offsite_utilization_type"] = self.offsite_utilization_type
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhPhotovoltaicDevice
        new_obj = cls()
        new_obj.check_dict_type(_input_dict)
        new_obj.base_attrs_from_dict(_input_dict)

        new_obj.photovoltaic_renewable_energy = _input_dict["photovoltaic_renewable_energy"]
        new_obj.array_size = _input_dict["array_size"]
        new_obj.utilization_factor = _input_dict["utilization_factor"]
        new_obj.location_type = _input_dict.get("location_type", None)
        new_obj.onsite_utilization_type = _input_dict.get("onsite_utilization_type", None)
        new_obj.offsite_utilization_type = _input_dict.get("offsite_utilization_type", None)

        return new_obj

    def __copy__(self):
        # type: () -> PhPhotovoltaicDevice
        return self.duplicate()

    def duplicate(self):
        # type: () -> PhPhotovoltaicDevice
        """Duplicate the device."""
        obj = PhPhotovoltaicDevice()
        obj.identifier = self.identifier
        obj.display_name = self.display_name
        obj.user_data = deepcopy(self.user_data)  # -- Shares nothing with a read-only source
        obj.photovoltaic_renewable_energy = self.photovoltaic_renewable_energy
        obj.array_size = self.array_size
        obj.utilization_factor = self.utilization_factor
        obj.location_type = self.location_type
        obj.onsite_utilization_type = self.onsite_utilization_type
        obj.offsite_utilization_type = self.offsite_utilization_type
        obj.percent_coverage = self.percent_coverage
        return obj


# -----------------------------------------------------------------------------


HELD_SET_MESSAGE = (
    "An HB Room's renewable_devices is read-only: the HB Rooms an array serves share it. Use "
    "ph_hvac.add_renewable_device(device) and ph_hvac.remove_renewable_device(device) instead."
)


def _refuse_held_set_change(self, *args, **kwargs):
    raise ReadOnlyError(HELD_SET_MESSAGE)


class HeldRenewableDevices(frozenset):
    """The read-only set of Renewable Energy Devices an HB Room holds. Changing it names the methods to use."""

    add = remove = discard = clear = pop = update = _refuse_held_set_change
    difference_update = intersection_update = symmetric_difference_update = _refuse_held_set_change


def check_renewable_device_identifier(_device):
    # type: (PhRenewableEnergyDevice) -> None
    """Raise if the object is not a Renewable Energy Device, or its identifier is not nonblank text (or a UUID)."""
    _shared_systems.check_system_identifier(_device, PhRenewableEnergyDevice, "Renewable Energy Device")


def _no_children(_device, _source_name):
    # type: (PhRenewableEnergyDevice, str) -> None
    """A Renewable Energy Device holds no child objects."""
    return None


def distinct_renewable_devices(_sources):
    # type: (Iterable[Tuple[str, Optional[PhRenewableEnergyDevice]]]) -> List[PhRenewableEnergyDevice]
    """Return one Renewable Energy Device per identifier, in the order the sources first use them.

    The same identifier on several HB Rooms is one array serving all of them. Raise
    ValueError if two different devices share an identifier, before either is chosen.
    Equal devices under different identifiers stay separate arrays.

    Arguments:
    ----------
        * _sources (Iterable[Tuple[str, Optional[PhRenewableEnergyDevice]]]): Each
            source's name (for messages, such as an HB Room's display name) with its device.

    Returns:
    --------
        * List[PhRenewableEnergyDevice]: The distinct devices.
    """
    return _shared_systems.distinct_systems(_sources, PhRenewableEnergyDevice, "Renewable Energy Device", _no_children)


class PhRenewableEnergyDeviceBuilder(object):
    """Constructor class for PH-Renewable-Energy-System objects."""

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict[str, Any]) -> PhRenewableEnergyDevice
        """Find the right device constructor class from the module based on the device_typename."""
        valid_device_type_names = [nm for nm in dir(sys.modules[__name__]) if nm.startswith("Ph")]

        device_typename = _input_dict["device_typename"]
        if device_typename not in valid_device_type_names:
            raise UnknownPhRenewableEnergyTypeError(valid_device_type_names, device_typename)
        device_class = getattr(sys.modules[__name__], device_typename)  # type: PhRenewableEnergyDevice
        new_device = device_class.from_dict(_input_dict)
        return new_device

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)
