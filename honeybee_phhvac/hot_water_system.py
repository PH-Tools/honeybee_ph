# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Honeybee-PH-HVAC: Hot Water System."""

from copy import deepcopy
from math import floor, fsum
from uuid import uuid4

try:
    from typing import Any, Dict, Iterable, List, Optional, Tuple
except Exception:
    pass  # IronPython

try:
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
except ImportError as e:
    raise ImportError("Failed to import ladybug_geometry", e)

try:
    from honeybee_phhvac import _shared_systems
    from honeybee_phhvac import hot_water_devices as hwd
    from honeybee_phhvac import hot_water_piping as hwp
    from honeybee_phhvac import hot_water_piping_method as hwpm
except ImportError as e:
    raise ImportError("Failed to import honeybee_phhvac", e)

try:
    from honeybee_ph_utils.enumerables import _exact_int
    from honeybee_ph_utils.identifiers import derived_id
    from honeybee_ph_utils.read_only import Freezable, is_read_only, make_read_only
except ImportError as e:
    raise ImportError("Failed to import honeybee_ph_utils", e)

try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


READ_ONLY_MESSAGE = (
    "This Hot Water System is read-only: the HB Rooms it serves share it. To change it, edit a copy "
    "and assign it to each of those HB Rooms: sys = ph_hvac.hot_water_system.duplicate(); (edit sys); "
    "ph_hvac.set_hot_water_system(sys). A separate installation needs a new Hot Water System with "
    "its own identifier."
)


class PhHotWaterSystem_FromDictError(Exception):
    def __init__(self, _expected_types, _input_type):
        self.msg = 'Error: Expected type of "{}". Got: {}'.format(_expected_types, _input_type)
        super(PhHotWaterSystem_FromDictError, self).__init__(self.msg)


class PhHotWaterSystem(Freezable):
    """A Passive House hot water system with tanks, heaters, distribution and recirculation piping.

    HB Rooms served by one system share it read-only (see as_read_only). duplicate() returns an
    editable copy with the same identifiers that shares nothing with this system.

    Attributes:
        identifier (str): Unique identifier for the system.
        id_num (int): Numeric identifier for the system.
        display_name (str): User-facing display name for the system.
        tank_1 (Optional[PhHvacHotWaterTank]): Primary hot water tank.
        tank_2 (Optional[PhHvacHotWaterTank]): Secondary hot water tank.
        tank_buffer (Optional[PhHvacHotWaterTank]): Buffer tank.
        tank_solar (Optional[PhHvacHotWaterTank]): Solar tank.
        piping_method (Optional[_PhHwPipingMethodBase]): The hot water piping calculation
            method. None leaves the choice to the exporter. Default: None.
    """

    def __init__(self):
        self._identifier = str(uuid4())
        self.id_num = 0
        self.display_name = "_unnamed_hot_water_system_"

        self.tank_1 = None  # type: Optional[hwd.PhHvacHotWaterTank]
        self.tank_2 = None  # type: Optional[hwd.PhHvacHotWaterTank]
        self.tank_buffer = None  # type: Optional[hwd.PhHvacHotWaterTank]
        self.tank_solar = None  # type: Optional[hwd.PhHvacHotWaterTank]

        self._heaters = {}  # type: Dict[str, hwd.PhHvacHotWaterHeater]
        self._distribution_piping = {}  # type: Dict[str, hwp.PhHvacPipeTrunk]
        self._recirc_piping = {}  # type: Dict[str, hwp.PhHvacPipeElement]

        self._number_tap_points = None  # type: Optional[int]
        self._piping_method = None  # type: Optional[hwpm._PhHwPipingMethodBase]

    @property
    def identifier(self):
        # type: () -> str
        """The system's identifier: one installation, whichever HB Rooms it serves."""
        return str(self._identifier)

    @identifier.setter
    def identifier(self, _in):
        self._identifier = _in

    @property
    def piping_method(self):
        # type: () -> Optional[hwpm._PhHwPipingMethodBase]
        """The hot water piping calculation method object, or None."""
        return self._piping_method

    @piping_method.setter
    def piping_method(self, _input):
        # type: (Optional[hwpm._PhHwPipingMethodBase]) -> None
        if _input is not None and not isinstance(_input, hwpm._PhHwPipingMethodBase):
            raise TypeError(
                "Error: piping_method must be a piping method object or None. Got: {}. "
                "Use PhHwPipingMethodBuilder.from_calc_method() to build one from a number.".format(type(_input))
            )
        self._piping_method = _input

    @property
    def total_distribution_pipe_length(self):
        # type: () -> float
        """Returns the total length of all trunk, branch, and fixture piping."""
        return sum(_.total_length for _ in self._distribution_piping.values())

    @property
    def total_home_run_fixture_pipe_length(self):
        # type: () -> float
        """Returns the total length of all fixture piping from end to end.

        NOTE: This method will count the branch and trunk lengths for EACH of
        the fixture pipes. The result will be a total hot-water transport length
        as if all the pipes were 'home-run' style. This value is used for the
        PHPP calculations and is not a true representation of the piping in the
        model.
        """
        return sum(_.total_home_run_fixture_length for _ in self._distribution_piping.values())

    @property
    def total_recirc_pipe_length(self):
        # type: () -> float
        """Returns the total length of all recirculation piping."""
        return fsum(_.length for _ in self._recirc_piping.values())  # -- Exact: the same in any pipe order

    @property
    def recirc_temp(self):
        # type: () -> float
        """Return the length weighted average of recirculation piping temperatures"""
        return self._recirc_average("water_temp_c", 60.0)

    @property
    def recirc_hours(self):
        # type: () -> int
        """Return the length-weighted average of recirculation piping hours, to the nearest hour."""
        average = self._recirc_average("daily_period", 24)
        # -- Half up, the same in IronPython 2.7 and CPython 3 (whose round() goes to even); a
        # -- float sum of 24 h pipes can come to 23.999..., so never truncate.
        return int(floor(round(average, 6) + 0.5))

    def _recirc_average(self, _attr, _default):
        # type: (str, float) -> float
        """The length-weighted average of a segment value over the recirculation piping.

        Summed exactly over every segment (fsum), so equal pipes give the same value in any order.
        """
        segments = [seg for pipe in self._recirc_piping.values() for seg in pipe.segments]
        length = fsum(seg.length for seg in segments)
        if not segments or length == 0:
            return _default
        return fsum(getattr(seg, _attr) * seg.length for seg in segments) / length

    @property
    def number_tap_points(self):
        # type: () -> int
        """The number of tap points: the explicit count if set (0 included), else the number of fixture pipes."""
        if self._number_tap_points is not None:
            return self._number_tap_points
        return sum(br.num_fixtures for br in self._distribution_piping.values())

    @number_tap_points.setter
    def number_tap_points(self, _input):
        # type: (Optional[int]) -> None
        """Set an explicit tap count (a whole number, 0 or more), or None to count the fixture pipes."""
        if _input is None:
            self._number_tap_points = None
            return
        count = _exact_int(_input)
        if count is None or count < 0:
            raise ValueError(
                "A Hot Water System's number_tap_points must be a whole number, 0 or more, or None to "
                "count its fixture pipes. Got: {!r}.".format(_input)
            )
        self._number_tap_points = count

    @property
    def heaters(self):
        # type: () -> ValuesView[hwd.PhHvacHotWaterHeater]
        """Returns a list of all the heaters on the system."""
        return self._heaters.values()

    def clear_heaters(self):
        """Remove all heaters from the system."""
        self._heaters = {}

    def add_heater(self, _heater):
        # type: (Optional[hwd.PhHvacHotWaterHeater]) -> None
        """Add a new hot-water heater to the system.

        Arguments:
        ----------
            * _heater (Optional[PhHvacHotWaterHeater]): The heater to add. If None, no action is taken.
        """
        if not _heater:
            return

        assert hasattr(_heater, "to_dict"), 'Error: HW-Heater "{}" is not serializable?'.format(_heater)
        hwp.insert_keyed(self._heaters, _heater.identifier, _heater, "Hot Water heaters", _strict=False)

    def add_distribution_piping(self, _distribution_piping, _key=None):
        # type: (Union[hwp.PhHvacPipeTrunk, hwp.PhHvacPipeBranch, hwp.PhHvacPipeElement], Optional[str]) -> None
        """Add a new distribution (branch, trunk, fixture) to the system.

        If a branch or fixture pipe is passed, a 0-length trunk will be created and the
        branch or fixture will be added to it before adding to the system. Those made
        here take identifiers derived from the pipe's, so the same input always gives
        the same Trunk.

        Arguments:
        ----------
            * _distribution_piping (Union[PhHvacPipeTrunk, PhHvacPipeBranch, PhHvacPipeElement]): The piping to add.
            * _key (Optional[str]): An optional key to use for storing the trunk.
        """

        if isinstance(_distribution_piping, hwp.PhHvacPipeTrunk):
            # -- Add the trunk to the collection
            new_trunk = _distribution_piping
        elif isinstance(_distribution_piping, hwp.PhHvacPipeBranch):
            # -- Build a new Trunk and add the branch to it
            new_trunk = _container(hwp.PhHvacPipeTrunk(), "trunk", _distribution_piping.identifier)
            new_trunk.add_branch(_distribution_piping)
        elif isinstance(_distribution_piping, hwp.PhHvacPipeElement):
            # -- Build a new Trunk and Branch, add the fixture to it
            new_branch = _container(hwp.PhHvacPipeBranch(), "branch", _distribution_piping.identifier)
            new_branch.add_fixture(_distribution_piping)
            new_trunk = _container(hwp.PhHvacPipeTrunk(), "trunk", new_branch.identifier)
            new_trunk.add_branch(new_branch)
        else:
            raise ValueError(
                'Error: Expected type of "PhPipeTrunk", "PhPipeBranch", or "PhPipeElement". Got: {}'.format(
                    type(_distribution_piping)
                )
            )

        hwp.insert_keyed(self._distribution_piping, _key or new_trunk.identifier, new_trunk, "Pipe Trunks")

    def clear_distribution_piping(self):
        """Clear all distribution piping (Trunks) from the system."""
        self._distribution_piping = {}

    @property
    def distribution_piping(self):
        # type: () -> ValuesView[hwp.PhHvacPipeTrunk]
        """Returns a list of all the distribution-piping (Trunks) in the system."""
        return self._distribution_piping.values()

    def add_recirc_piping(self, _recirc_piping, _key=None):
        # type: (hwp.PhHvacPipeElement, Optional[str]) -> None
        """Add a new recirculation pipe element to the system.

        Arguments:
        ----------
            * _recirc_piping (PhHvacPipeElement): The recirculation pipe element to add.
            * _key (Optional[str]): An optional key to use for storing the pipe element.
        """
        hwp.insert_keyed(self._recirc_piping, _key or _recirc_piping.identifier, _recirc_piping, "recirculation pipes")

    def clear_recirc_piping(self):
        """Remove all recirculation piping from the system."""
        self._recirc_piping = {}

    @property
    def recirc_piping(self):
        # type: () -> ValuesView[hwp.PhHvacPipeElement]
        """Returns a list of all the recirculation-piping objects in the system."""
        return self._recirc_piping.values()

    @property
    def tanks(self):
        # type: () -> list[hwd.PhHvacHotWaterTank | None]
        """Return a list of the system tanks in order (1, 2, buffer, solar)."""
        return [self.tank_1, self.tank_2, self.tank_buffer, self.tank_solar]

    def to_dict(self, abridged=False, _include_properties=False):
        # type: (bool, bool) -> dict[str, dict]
        d = {}
        if abridged:
            d["type"] = "PhHvacHotWaterSystemAbridged"
        else:
            d["type"] = "PhHvacHotWaterSystemPh"

        d["id_num"] = self.id_num
        d["identifier"] = self.identifier
        d["display_name"] = self.display_name
        if self.tank_1:
            d["tank_1"] = self.tank_1.to_dict(_include_properties)
        if self.tank_2:
            d["tank_2"] = self.tank_2.to_dict(_include_properties)
        if self.tank_buffer:
            d["tank_buffer"] = self.tank_buffer.to_dict(_include_properties)
        if self.tank_solar:
            d["tank_solar"] = self.tank_solar.to_dict(_include_properties)

        d["heaters"] = {}
        for heater in self.heaters:
            d["heaters"][heater.identifier] = heater.to_dict(_include_properties)

        d["distribution_piping"] = {}
        for distribution_piping in self.distribution_piping:
            d["distribution_piping"][distribution_piping.identifier] = distribution_piping.to_dict(_include_properties)

        d["recirc_piping"] = {}
        for recirc_piping in self.recirc_piping:
            d["recirc_piping"][recirc_piping.identifier] = recirc_piping.to_dict(_include_properties)

        d["number_tap_points"] = self._number_tap_points
        d["recirc_temp"] = self.recirc_temp
        d["recirc_hours"] = self.recirc_hours
        if self.piping_method is not None:
            d["piping_method"] = self.piping_method.to_dict()

        if _include_properties:
            d["total_distribution_pipe_length"] = self.total_distribution_pipe_length
            d["total_home_run_fixture_pipe_length"] = self.total_home_run_fixture_pipe_length
            d["total_recirc_pipe_length"] = self.total_recirc_pipe_length

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict) -> PhHotWaterSystem
        valid_types = ("PhHvacHotWaterSystemPh", "PhHvacHotWaterSystemAbridged")
        if _input_dict["type"] not in valid_types:
            raise PhHotWaterSystem_FromDictError(valid_types, _input_dict["type"])

        new_system = cls()
        new_system.identifier = _input_dict.get("identifier", str(uuid4()))
        new_system.id_num = _input_dict["id_num"]
        new_system.display_name = _input_dict["display_name"]

        if _input_dict.get("tank_1", None):
            new_system.tank_1 = hwd.PhHvacHotWaterTank.from_dict(_input_dict["tank_1"])
        if _input_dict.get("tank_2", None):
            new_system.tank_2 = hwd.PhHvacHotWaterTank.from_dict(_input_dict["tank_2"])
        if _input_dict.get("tank_buffer", None):
            new_system.tank_buffer = hwd.PhHvacHotWaterTank.from_dict(_input_dict["tank_buffer"])
        if _input_dict.get("tank_solar", None):
            new_system.tank_solar = hwd.PhHvacHotWaterTank.from_dict(_input_dict["tank_solar"])

        for heater_dict in _input_dict["heaters"].values():
            new_system.add_heater(hwd.PhHvacHotWaterHeaterBuilder.from_dict(heater_dict))

        for distribution_piping_dict in _input_dict["distribution_piping"].values():
            new_system.add_distribution_piping(hwp.PhHvacPipeTrunk.from_dict(distribution_piping_dict))

        for recirc_piping_dict in _input_dict["recirc_piping"].values():
            new_system.add_recirc_piping(hwp.PhHvacPipeElement.from_dict(recirc_piping_dict))

        new_system.number_tap_points = _input_dict.get("number_tap_points")

        if _input_dict.get("piping_method", None) is not None:
            new_system.piping_method = hwpm.PhHwPipingMethodBuilder.from_dict(_input_dict["piping_method"])

        return new_system

    def apply_properties_from_dict(self, abridged_data):
        return

    def __copy__(self):
        # type: () -> PhHotWaterSystem
        new_obj = PhHotWaterSystem()
        new_obj.identifier = self.identifier
        new_obj.id_num = self.id_num
        new_obj.display_name = self.display_name

        if self.tank_1:
            new_obj.tank_1 = self.tank_1.duplicate()
        if self.tank_2:
            new_obj.tank_2 = self.tank_2.duplicate()
        if self.tank_buffer:
            new_obj.tank_buffer = self.tank_buffer.duplicate()
        if self.tank_solar:
            new_obj.tank_solar = self.tank_solar.duplicate()

        for k, v in self._heaters.items():
            new_obj.add_heater(v.duplicate())

        for k, v in self._distribution_piping.items():
            new_obj.add_distribution_piping(v.duplicate(), _key=k)

        for k, v in self._recirc_piping.items():
            new_obj.add_recirc_piping(v.duplicate(), _key=k)

        new_obj._number_tap_points = self._number_tap_points

        if self.piping_method is not None:
            new_obj.piping_method = self.piping_method.duplicate()

        return new_obj

    def duplicate(self):
        # type: () -> PhHotWaterSystem
        """Return an editable copy with the same identifiers that shares nothing with this system."""
        return self.__copy__()

    @property
    def is_read_only(self):
        # type: () -> bool
        """True for a system held by HB Rooms. duplicate() returns an editable copy."""
        return is_read_only(self)

    def as_read_only(self):
        # type: () -> PhHotWaterSystem
        """Return a read-only system that HB Rooms can share: this one if it already is, else a copy.

        The copy keeps every identifier and shares nothing with this system, which stays editable.
        """
        if self.is_read_only:
            return self
        # -- A deep copy, so nothing the caller holds (tanks, heaters, piping) is frozen or shared.
        return make_read_only(deepcopy(self), READ_ONLY_MESSAGE)

    def durable_dict(self):
        # type: () -> Dict[str, Any]
        """The system's dict without 'id_num', which an exporter assigns, or derived averages: what identity compares."""
        d = self.to_dict()
        d.pop("id_num", None)
        # -- Averages derived from the piping: the pipes themselves are compared, and float
        # -- sums taken in another order would differ.
        d.pop("recirc_temp", None)
        d.pop("recirc_hours", None)
        return d

    def has_same_configuration(self, other):
        # type: (PhHotWaterSystem) -> bool
        """True if the two systems are the same installation: same type, identifiers, tanks, heaters,
        piping, tap count and piping method. The exporter-assigned 'id_num' is ignored."""
        if self is other:
            return True
        return type(self) is type(other) and self.durable_dict() == other.durable_dict()

    def prefixed(self, prefix):
        # type: (str) -> PhHotWaterSystem
        """Return a new physical installation copied from this one, its identifiers derived from the prefix.

        The system, its tanks, heaters and every pipe get new identifiers. HB Rooms copied
        with the same prefix derive the same ones, so a system shared before the copy stays
        shared after it. A blank prefix returns this system: the copy is the same
        installation (a design option, or a label).

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Rooms.

        Returns:
        --------
            * PhHotWaterSystem: The new, editable system, or this one for a blank prefix.
        """
        if not isinstance(prefix, _TEXT):
            raise TypeError("Expected a text prefix for a Hot Water System. Got: {!r}.".format(prefix))
        if not prefix.strip():
            return self
        new_obj = self.duplicate()
        new_obj.identifier = derived_id("hot_water_system", prefix, self.identifier)
        new_obj.tank_1 = self.tank_1.prefixed(prefix) if self.tank_1 else None
        new_obj.tank_2 = self.tank_2.prefixed(prefix) if self.tank_2 else None
        new_obj.tank_buffer = self.tank_buffer.prefixed(prefix) if self.tank_buffer else None
        new_obj.tank_solar = self.tank_solar.prefixed(prefix) if self.tank_solar else None
        new_obj.clear_heaters()
        for heater in self.heaters:
            new_obj.add_heater(heater.prefixed(prefix))
        new_obj.clear_distribution_piping()
        for trunk in self.distribution_piping:
            new_obj.add_distribution_piping(trunk.prefixed(prefix))
        new_obj.clear_recirc_piping()
        for pipe in self.recirc_piping:
            new_obj.add_recirc_piping(pipe.prefixed(prefix))
        return new_obj

    def __str__(self):
        return "{}: id={}".format(self.__class__.__name__, self.id_num)

    def __repr__(self):
        """Properties representation."""
        return "{!r}(id_num={!r}, tank_1={!r}, tank_2={!r}, tank_buffer={!r}, tank_solar={!r})".format(
            self.__class__.__name__,
            self.id_num,
            self.tank_1,
            self.tank_2,
            self.tank_buffer,
            self.tank_solar,
        )

    def ToString(self):
        """Overwrite .NET ToString."""
        return self.__repr__()

    def __add__(self, other):
        # type: (PhHotWaterSystem) -> PhHotWaterSystem
        """Return a new, editable system holding copies of both systems' heaters and piping (and self's tanks).

        The sum is a different installation from either, so its identifier derives from both.
        """
        new_obj = self.duplicate()
        new_obj.identifier = derived_id("hot_water_system_sum", self.identifier, other.identifier)

        for heater in other.heaters:
            new_obj.add_heater(heater.duplicate())
        for distribution_pipe in other.distribution_piping:
            new_obj.add_distribution_piping(distribution_pipe.duplicate())
        for recirc_pipe in other.recirc_piping:
            new_obj.add_recirc_piping(recirc_pipe.duplicate())

        if self._number_tap_points is not None or other._number_tap_points is not None:
            # -- If either has its tap count set explicitly, the sum's is explicit too.
            new_obj.number_tap_points = self.number_tap_points + other.number_tap_points
        else:
            # -- If neither obj's have their tap-point number set explicitly by the user
            # -- Set as None, which will return the length of the Branch Piping dict by default.
            new_obj._number_tap_points = None

        return new_obj

    def __radd__(self, other):
        # type: (PhHotWaterSystem) -> PhHotWaterSystem
        if isinstance(other, int):
            return self
        else:
            return self + other

    def __eq__(self, other):
        # type: (PhHotWaterSystem) -> bool
        if not isinstance(other, PhHotWaterSystem):
            return False

        if self.id_num != other.id_num:
            return False

        if self.tank_1 != other.tank_1:
            return False
        if self.tank_2 != other.tank_2:
            return False
        if self.tank_buffer != other.tank_buffer:
            return False
        if self.tank_solar != other.tank_solar:
            return False

        if len(self.heaters) != len(other.heaters):
            return False
        for heater in self.heaters:
            if heater not in other.heaters:
                return False

        if len(self.distribution_piping) != len(other.distribution_piping):
            return False
        for distribution_pipe in self.distribution_piping:
            if distribution_pipe not in other.distribution_piping:
                return False

        if len(self.recirc_piping) != len(other.recirc_piping):
            return False
        for recirc_pipe in self.recirc_piping:
            if recirc_pipe not in other.recirc_piping:
                return False

        if self.number_tap_points != other.number_tap_points:
            return False

        if self.piping_method != other.piping_method:
            return False

        return True

    def move(self, moving_vec3D):
        # type: (Point3D) -> PhHotWaterSystem
        """Move the System's piping along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): A vector with the direction and distance to move.

        Returns:
        --------
            * PhHotWaterSystem: A new PhHotWaterSystem object with the moved piping.
        """
        new_system = self.duplicate()
        new_system.clear_distribution_piping()
        new_system.clear_recirc_piping()

        for k, pipe in self._distribution_piping.items():
            new_system.add_distribution_piping(pipe.move(moving_vec3D), _key=k)

        for k, pipe in self._recirc_piping.items():
            new_system.add_recirc_piping(pipe.move(moving_vec3D), _key=k)

        return new_system

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Point3D, float, Point3D) -> PhHotWaterSystem
        """Rotate the System's piping by a certain angle around an axis and origin.

        Right hand rule applies:
        If axis has a positive orientation, rotation will be clockwise.
        If axis has a negative orientation, rotation will be counterclockwise.

        Arguments:
        ----------
            * axis_vec3D (Vector3D): A vector representing the axis of rotation.
            * angle_degrees (float): An angle for rotation in degrees.
            * origin_pt3D (Point3D): The origin around which the object will be rotated.

        Returns:
        --------
            * PhHotWaterSystem: A new PhHotWaterSystem object with the rotated piping.
        """
        new_system = self.duplicate()
        new_system.clear_distribution_piping()
        new_system.clear_recirc_piping()

        for k, pipe in self._distribution_piping.items():
            new_system.add_distribution_piping(pipe.rotate(axis_vec3D, angle_degrees, origin_pt3D), _key=k)

        for k, pipe in self._recirc_piping.items():
            new_system.add_recirc_piping(pipe.rotate(axis_vec3D, angle_degrees, origin_pt3D), _key=k)

        return new_system

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> PhHotWaterSystem
        """Rotate the System's piping counterclockwise in the XY plane by a certain angle.

        Arguments:
        ----------
            * angle_degrees (float): An angle in degrees.
            * origin_pt3D (Point3D): The origin around which the object will be rotated.

        Returns:
        --------
            * PhHotWaterSystem: A new PhHotWaterSystem object with the rotated piping.
        """
        new_system = self.duplicate()
        new_system.clear_distribution_piping()
        new_system.clear_recirc_piping()

        for k, pipe in self._distribution_piping.items():
            new_system.add_distribution_piping(pipe.rotate_xy(angle_degrees, origin_pt3D), _key=k)

        for k, pipe in self._recirc_piping.items():
            new_system.add_recirc_piping(pipe.rotate_xy(angle_degrees, origin_pt3D), _key=k)

        return new_system

    def reflect(self, normal_vec3D, origin_pt3D):
        # type: (Vector3D, Point3D) -> PhHotWaterSystem
        """Reflect the System's piping across a plane with the input normal vector and origin.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): The normal vector for the reflection plane. THIS VECTOR MUST BE NORMALIZED.
            * origin_pt3D (Point3D): The origin from which to reflect.

        Returns:
        --------
            * PhHotWaterSystem: A new PhHotWaterSystem object with the reflected piping.
        """
        new_system = self.duplicate()
        new_system.clear_distribution_piping()
        new_system.clear_recirc_piping()

        for k, pipe in self._distribution_piping.items():
            new_system.add_distribution_piping(pipe.reflect(normal_vec3D, origin_pt3D), _key=k)

        for k, pipe in self._recirc_piping.items():
            new_system.add_recirc_piping(pipe.reflect(normal_vec3D, origin_pt3D), _key=k)

        return new_system

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> PhHotWaterSystem
        """Scale the System's piping by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): How much the piping should be scaled.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, it will be scaled from the World origin (0, 0, 0).

        Returns:
        --------
            * PhHotWaterSystem: A new PhHotWaterSystem object with the scaled piping.
        """
        new_system = self.duplicate()
        new_system.clear_distribution_piping()
        new_system.clear_recirc_piping()

        for k, pipe in self._distribution_piping.items():
            new_system.add_distribution_piping(pipe.scale(scale_factor, origin_pt3D), _key=k)

        for k, pipe in self._recirc_piping.items():
            new_system.add_recirc_piping(pipe.scale(scale_factor, origin_pt3D), _key=k)

        return new_system


def _container(_pipe, _kind, _source_identifier):
    # type: (Any, str, str) -> Any
    """Give a Trunk or Branch made around a bare pipe an identifier (and name) derived from that pipe's."""
    _pipe.identifier = derived_id("hot_water_pipe_{}_around".format(_kind), _source_identifier)
    _pipe.display_name = _pipe.identifier
    _pipe.pipe_element.identifier = derived_id("hot_water_pipe_element_around", _pipe.identifier)
    _pipe.pipe_element.display_name = _pipe.pipe_element.identifier
    return _pipe


def check_hot_water_system(_system, _source_name):
    # type: (PhHotWaterSystem, str) -> None
    """Raise if the object is not a valid Hot Water System: its identifier, and its children (see _check_children)."""
    check_hot_water_system_identifier(_system)
    _check_children(_system, _source_name)


def distinct_hot_water_systems(_sources):
    # type: (Iterable[Tuple[str, Optional[PhHotWaterSystem]]]) -> List[PhHotWaterSystem]
    """Return one Hot Water System per identifier, in the order the sources first use them.

    The same identifier on several HB Rooms is one installation serving all of them.
    Raise ValueError if two different systems share an identifier, before either is
    chosen. The exporter-assigned 'id_num' is not compared.

    Arguments:
    ----------
        * _sources (Iterable[Tuple[str, Optional[PhHotWaterSystem]]]): Each source's
            name (for messages, such as an HB Room's display name) with its system, or None.

    Returns:
    --------
        * List[PhHotWaterSystem]: The distinct systems.
    """
    return _shared_systems.distinct_systems(_sources, PhHotWaterSystem, "Hot Water System", _check_children)


def check_hot_water_system_identifier(_system):
    # type: (PhHotWaterSystem) -> None
    """Raise if the object is not a Hot Water System, or its identifier is not nonblank text (or a UUID)."""
    _shared_systems.check_system_identifier(_system, PhHotWaterSystem, "Hot Water System")


def _children(_system):
    # type: (PhHotWaterSystem) -> Iterable[Tuple[str, Any, List[Any]]]
    """Yield (kind, child, siblings) for every tank, heater and pipe of the system.

    siblings is the list the child sits in when the file keys that list by identifier
    (a Trunk's Branches, a Branch's fixture pipes), else an empty list.
    """
    for tank in _system.tanks:
        if tank:
            yield "tank", tank, []
    for heater in _system.heaters:
        yield "heater", heater, []
    pipes = []  # type: List[hwp.PhHvacPipeElement]
    trunks = list(_system.distribution_piping)
    for trunk in trunks:
        yield "trunk", trunk, trunks  # -- Stored under another key, a file keeps one
        pipes.append(trunk.pipe_element)
        for branch in trunk.branches:
            yield "branch", branch, trunk.branches
            pipes.append(branch.pipe_element)
            for fixture in branch.fixtures:
                yield "pipe", fixture, branch.fixtures
                pipes.append(fixture)
    recirc = list(_system.recirc_piping)
    for pipe in recirc:
        yield "recirculation pipe", pipe, recirc
    for pipe in pipes + recirc:
        yield "pipe", pipe, []
        segments = pipe.segments
        for segment in segments:
            yield "pipe segment", segment, segments


def _check_children(_system, _source_name):
    # type: (PhHotWaterSystem, str) -> None
    """Raise if the system holds two different tanks, heaters or pipes under one identifier.

    Children are owned by their system: two systems may each hold a copy of one source
    child, but within one system an identifier is one child, and an equal copy of it
    (one Grasshopper fixture pipe given to two Branches) is that child. A Trunk or Branch
    may share its identifier with its own pipe element, as PH-Composer files do: they are
    different kinds of object, and nothing looks them up together. Tanks and heaters are
    one kind, because PHX collects both by identifier. A Trunk listing
    one Branch twice, or a Branch one fixture pipe twice, is refused: the file keys
    those lists by identifier, so saving would silently drop one.
    """
    same_kind = {"heater": "tank", "recirculation pipe": "pipe"}
    first = {}  # type: Dict[Tuple[str, str], Dict[str, Any]]
    conflicts = set()
    repeated = set()
    counted = {}  # type: Dict[int, List[Any]] # -- Holds each list, so no id is reused while we run
    for kind, child, siblings in _children(_system):
        key = (same_kind.get(kind, kind), child.identifier)
        if first.setdefault(key, child.to_dict()) != child.to_dict():
            conflicts.add(child.identifier)
        if siblings and id(siblings) not in counted:  # -- Each list once
            counted[id(siblings)] = siblings
            ids = [c.identifier for c in siblings]
            repeated.update("{} {}".format(kind, i) for i in set(ids) if ids.count(i) > 1)
    if conflicts:
        raise ValueError(
            "Hot Water System '{}' on {} holds different tanks, heaters or pipes under the identifiers {}. "
            "Give each its own identifier.".format(_system.display_name, _source_name, sorted(conflicts))
        )
    if repeated:
        raise ValueError(
            "Hot Water System '{}' on {} lists the same {} twice in one Trunk or Branch, or among its "
            "Trunks or recirculation pipes. A saved file keeps only one: give each its own identifier, or "
            "list it once.".format(_system.display_name, _source_name, ", ".join(sorted(repeated)))
        )


def _pipe_identifiers(_system):
    # type: (PhHotWaterSystem) -> set
    """The identifiers of the system's Trunks and recirculation pipes."""
    return set(t.identifier for t in _system.distribution_piping) | set(p.identifier for p in _system.recirc_piping)


def merge_v1_hot_water_copies(_systems):
    # type: (List[Optional[PhHotWaterSystem]]) -> List[Optional[PhHotWaterSystem]]
    """Load v1 copies of one installation saved under several identifiers as the first of them.

    v1 gave every copied HB Room (Room.duplicate, Model.duplicate and the components built
    on them) a copy of its Hot Water System with a new identifier and the same pipes. A pipe
    belongs to one system, so systems that list the same Trunk or recirculation pipe and are
    equal in all but their identifier are one installation. Systems without pipes stay
    separate: a plant and tap count copied to each dwelling may be one installation each.

    Arguments:
    ----------
        * _systems (List[Optional[PhHotWaterSystem]]): Each v1 HB Room's system, or None.

    Returns:
    --------
        * List[Optional[PhHotWaterSystem]]: The same list, each copy replaced by its first.
    """
    firsts = []  # type: List[Tuple[Dict[str, Any], PhHotWaterSystem]]
    replacement = {}  # type: Dict[str, PhHotWaterSystem]
    for system in _systems:
        if system is None or system.identifier in replacement:
            continue
        replacement[system.identifier] = system
        pipes = _pipe_identifiers(system)
        if not pipes:
            continue
        content = system.durable_dict()
        content.pop("identifier", None)
        for first_content, first in firsts:
            if pipes & _pipe_identifiers(first) and first_content == content:
                replacement[system.identifier] = first
                break
        else:
            firsts.append((content, system))
    return [replacement[s.identifier] if s is not None else None for s in _systems]
