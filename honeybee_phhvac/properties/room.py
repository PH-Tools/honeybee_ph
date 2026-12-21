# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Room Passive-House-HVAC-Equipment Properties."""

try:
    from typing import Any, Dict, Optional, Set
except ImportError:
    pass  # Python2.7

try:
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.geometry3d.pointvector import Point3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee import room
    from honeybee.properties import RoomProperties
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph import space
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

try:
    from honeybee_phhvac import hot_water_system, renewable_devices, ventilation
    from honeybee_phhvac.heat_pumps import PhHeatPumpSystem, PhHeatPumpSystemBuilder
    from honeybee_phhvac.heating import PhHeatingSystem, PhHeatingSystemBuilder
    from honeybee_phhvac.hot_water_system import PhHotWaterSystem
    from honeybee_phhvac.renewable_devices import PhRenewableEnergyDevice, PhRenewableEnergyDeviceBuilder
    from honeybee_phhvac.supportive_device import PhSupportiveDevice
    from honeybee_phhvac.ventilation import PhExhaustDeviceBuilder, PhVentilationSystem, _ExhaustVentilatorBase
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_phhvac:\n\t{}".format(e))

try:
    from honeybee_ph_utils.read_only import make_read_only
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


class RoomPhHvacProperties_FromDictError(Exception):
    def __init__(self, _expected_types, _input_type):
        self.msg = 'Error: Expected type of "{}". Got: {}'.format(_expected_types, _input_type)
        super(RoomPhHvacProperties_FromDictError, self).__init__(self.msg)


class RoomPhHvacProperties(object):
    def __init__(self, _host):
        # type: (Optional[RoomProperties]) -> None
        self._host = _host
        self.id_num = 0
        self._ventilation_system = None  # type: Optional[PhVentilationSystem] # -- Read-only, shared
        self._heating_systems = set()  # type: set[PhHeatingSystem]
        self._heat_pump_systems = set()  # type: set[PhHeatPumpSystem]
        self._exhaust_vent_devices = set()  # type: set[_ExhaustVentilatorBase]
        self._supportive_devices = set()  # type: set[PhSupportiveDevice]
        self._renewable_devices = {}  # type: Dict[str, PhRenewableEnergyDevice] # -- Read-only, shared
        self._hot_water_system = None  # type: Optional[PhHotWaterSystem] # -- Read-only, shared

    @property
    def host(self):
        # type: () -> Optional[RoomProperties]
        return self._host

    @property
    def ventilation_system(self):
        # type: () -> Optional[PhVentilationSystem]
        """The read-only Ventilation System serving this HB Room's PH Spaces, or None.

        HB Rooms served by one system share it. To change it, assign an edited copy to
        each of them: sys = ph_hvac.ventilation_system.duplicate(); (edit sys);
        ph_hvac.set_ventilation_system(sys).
        """
        if self._ventilation_system is not None and not self._ventilation_system.is_read_only:
            # -- copy.deepcopy() of an HB Room copies the system without its protection. The copy
            # -- belongs to the deep copy alone, so protect it in place: HB Rooms copied together
            # -- keep sharing it.
            self._ventilation_system = make_read_only(self._ventilation_system, ventilation.READ_ONLY_MESSAGE)
        return self._ventilation_system

    @property
    def heating_systems(self):
        # type: () -> Set[PhHeatingSystem]
        return self._heating_systems

    @property
    def heat_pump_systems(self):
        # type: () -> Set[PhHeatPumpSystem]
        return self._heat_pump_systems

    @property
    def exhaust_vent_devices(self):
        # type: () -> Set[_ExhaustVentilatorBase]
        return self._exhaust_vent_devices

    @property
    def supportive_devices(self):
        # type: () -> Set[PhSupportiveDevice]
        return self._supportive_devices

    @property
    def renewable_devices(self):
        # type: () -> renewable_devices.HeldRenewableDevices
        """The read-only Renewable Energy Devices (PV arrays) serving this HB Room.

        HB Rooms served by one array share it. Use add_renewable_device() and
        remove_renewable_device() to change which arrays serve this HB Room.
        """
        if any(not d.is_read_only or k != d.identifier for k, d in self._renewable_devices.items()):
            # -- After copy.deepcopy() of an HB Room: protect the copies in place (see ventilation_system),
            # -- keyed by their identifiers as they are now (a copy may be renamed before it is protected).
            # -- Raises, rather than keeping one, if two different devices now share an identifier.
            name = "HB Room '{}'".format(self._host_name())
            devices = renewable_devices.distinct_renewable_devices(
                [(name, d) for d in sorted(self._renewable_devices.values())]
            )
            self._renewable_devices = dict(
                (device.identifier, make_read_only(device, renewable_devices.READ_ONLY_MESSAGE)) for device in devices
            )
        return renewable_devices.HeldRenewableDevices(self._renewable_devices.values())

    def _set_renewable_devices(self, _devices):
        # type: (Any) -> None
        """Make these devices the ones serving this HB Room, all or none: each is checked before any is stored."""
        held = RoomPhHvacProperties(self._host)
        for device in _devices:
            held.add_renewable_device(device)
        self._renewable_devices = held._renewable_devices

    @property
    def hot_water_system(self):
        # type: () -> Optional[PhHotWaterSystem]
        """The read-only Hot Water System serving this HB Room, or None.

        HB Rooms served by one system share it. To change it, assign an edited copy to
        each of them: sys = ph_hvac.hot_water_system.duplicate(); (edit sys);
        ph_hvac.set_hot_water_system(sys).
        """
        if self._hot_water_system is not None and not self._hot_water_system.is_read_only:
            # -- After copy.deepcopy() of an HB Room: protect the copy in place (see ventilation_system).
            self._hot_water_system = make_read_only(self._hot_water_system, hot_water_system.READ_ONLY_MESSAGE)
        return self._hot_water_system

    def set_ventilation_system(self, _ventilation_system):
        # type: (Optional[PhVentilationSystem]) -> None
        """Set the Ventilation System serving this HB Room, or None for no mechanical ventilation.

        An editable system is copied, so later edits to it never reach this HB Room. Assign
        the same system (or a read-only one) to every HB Room it serves.
        """
        if _ventilation_system is None:
            self._ventilation_system = None
            return
        ventilation.check_ventilation_system_identifier(_ventilation_system)
        self._ventilation_system = _ventilation_system.as_read_only()

    def _transform_shared_systems(self, method, *args):
        # type: (str, Any) -> None
        """Replace the shared Ventilation and Hot Water Systems with transformed, read-only copies.

        Renewable Energy Devices hold no geometry, so they stay as they are.

        Identifiers are kept, so HB Rooms transformed together still link to one system when saved.
        """
        if self.ventilation_system is not None:
            moved = getattr(self.ventilation_system, method)(*args)
            self._ventilation_system = make_read_only(moved, ventilation.READ_ONLY_MESSAGE)
        if self.hot_water_system is not None:
            moved = getattr(self.hot_water_system, method)(*args)
            self._hot_water_system = make_read_only(moved, hot_water_system.READ_ONLY_MESSAGE)

    def add_prefix(self, prefix):
        # type: (str) -> None
        """Make this HB Room's Ventilation and Hot Water Systems and Renewable Energy Devices new physical
        installations, named by the prefix.

        Called by Honeybee's Room.add_prefix. Every HB Room copied with the same prefix
        derives the same new identifiers, so a system shared before the copy stays shared
        after it. A blank prefix keeps the system.

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Room.
        """
        if self.ventilation_system is not None:
            self.set_ventilation_system(self.ventilation_system.prefixed(prefix))
        if self.hot_water_system is not None:
            self.set_hot_water_system(self.hot_water_system.prefixed(prefix))
        self._set_renewable_devices([device.prefixed(prefix) for device in sorted(self.renewable_devices)])

    def add_heating_system(self, _heating_system):
        # type: (Optional[PhHeatingSystem]) -> None
        """Add a Heating System serving the Room."""
        if _heating_system:
            self._heating_systems.add(_heating_system)

    def add_heat_pump_system(self, _heat_pump_system):
        # type: (Optional[PhHeatPumpSystem]) -> None
        """Add a Heat Pump System serving the Room."""
        if _heat_pump_system:
            self._heat_pump_systems.add(_heat_pump_system)

    def add_exhaust_vent_device(self, _exhaust_vent_device):
        # type: (Optional[_ExhaustVentilatorBase]) -> None
        """Add an Exhaust Vent Device serving the Room."""
        if _exhaust_vent_device:
            self._exhaust_vent_devices.add(_exhaust_vent_device)

    def add_supportive_device(self, _supportive_device):
        # type: (Optional[PhSupportiveDevice]) -> None
        """Add a Supportive Device serving the Room."""
        if _supportive_device:
            self._supportive_devices.add(_supportive_device)

    def add_renewable_device(self, _renewable_device):
        # type: (Optional[PhRenewableEnergyDevice]) -> None
        """Add a Renewable Energy Device (PV array) serving this HB Room. None adds nothing.

        An editable device is copied, so later edits to it never reach this HB Room. Assign
        the same device (or a read-only one) to every HB Room it serves. Adding an equal
        device again changes nothing; a different device under a stored identifier is refused.
        """
        if _renewable_device is None:
            return
        renewable_devices.check_renewable_device_identifier(_renewable_device)
        self.renewable_devices  # -- Keys follow the identifiers (see renewable_devices)
        held = self._renewable_devices.get(_renewable_device.identifier)
        if held is not None:
            # -- Raises, naming the differing fields, if the two are not one array.
            renewable_devices.distinct_renewable_devices(
                [
                    ("HB Room '{}'".format(self._host_name()), held),
                    ("the device added to it", _renewable_device),
                ]
            )
            return
        self._renewable_devices[_renewable_device.identifier] = _renewable_device.as_read_only()

    def remove_renewable_device(self, _renewable_device):
        # type: (Any) -> None
        """Stop a Renewable Energy Device (or the one with this identifier) serving this HB Room.

        The device keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        if isinstance(_renewable_device, PhRenewableEnergyDevice):
            key = _renewable_device.identifier
        elif isinstance(_renewable_device, _TEXT):
            key = _renewable_device
        else:
            raise TypeError(
                "Expected a Renewable Energy Device or its identifier. Got: {!r}.".format(_renewable_device)
            )
        self.renewable_devices  # -- Keys follow the identifiers (see renewable_devices)
        if key not in self._renewable_devices:
            raise KeyError("Renewable Energy Device {!r} does not serve HB Room '{}'.".format(key, self._host_name()))
        del self._renewable_devices[key]

    def set_hot_water_system(self, _hot_water_system):
        # type: (Optional[PhHotWaterSystem]) -> None
        """Set the Hot Water System serving this HB Room, or None for none.

        An editable system is copied, so later edits to it never reach this HB Room. Assign
        the same system (or a read-only one) to every HB Room it serves.
        """
        if _hot_water_system is None:
            self._hot_water_system = None
            return
        # -- Checked here too, so a standalone HB Room never saves a system its file would truncate.
        hot_water_system.check_hot_water_system(_hot_water_system, "HB Room '{}'".format(self._host_name()))
        self._hot_water_system = _hot_water_system.as_read_only()

    def _host_name(self):
        # type: () -> str
        return str(getattr(self._host, "display_name", None) or "?")

    def clear_systems(self):
        """Clear all the HVAC Systems from the Room."""
        self._ventilation_system = None
        self._heating_systems.clear()
        self._heat_pump_systems.clear()
        self._exhaust_vent_devices.clear()
        self._supportive_devices.clear()
        self._renewable_devices = {}
        self._hot_water_system = None

    def to_dict(self, abridged=False):
        # type: (bool) -> Dict[str, Any]
        d = {}

        if abridged:
            d["type"] = "RoomPhHvacPropertiesAbridged"
        else:
            d["type"] = "RoomPhHvacProperties"

        d["id_num"] = self.id_num

        if abridged:
            # -- Resolved against the Model's 'ventilation_systems'
            d["ventilation_system_id"] = self.ventilation_system.identifier if self.ventilation_system else None
        else:
            d["ventilation_system"] = self.ventilation_system.to_dict() if self.ventilation_system else None

        d["heating_systems"] = [sys.to_dict() for sys in sorted([_ for _ in self.heating_systems if _ is not None])]

        d["heat_pump_systems"] = [sys.to_dict() for sys in sorted([_ for _ in self.heat_pump_systems if _ is not None])]

        d["exhaust_vent_devices"] = [
            sys.to_dict() for sys in sorted([_ for _ in self.exhaust_vent_devices if _ is not None])
        ]

        d["supportive_devices"] = [
            device.to_dict() for device in sorted([_ for _ in self.supportive_devices if _ is not None])
        ]

        if abridged:
            # -- Resolved against the Model's 'renewable_devices'
            d["renewable_device_ids"] = sorted(device.identifier for device in self.renewable_devices)
        else:
            d["renewable_devices"] = [device.to_dict() for device in sorted(self.renewable_devices)]

        if abridged:
            # -- Resolved against the Model's 'hot_water_systems'
            d["hot_water_system_id"] = self.hot_water_system.identifier if self.hot_water_system else None
        else:
            d["hot_water_system"] = self.hot_water_system.to_dict() if self.hot_water_system else None

        return {"ph_hvac": d}

    @classmethod
    def from_dict(cls, _input_dict, host):
        # type: (Dict[str, Any], Optional[RoomProperties]) -> RoomPhHvacProperties
        valid_types = ("RoomPhHvacProperties", "RoomPhHvacPropertiesAbridged")

        if _input_dict["type"] not in valid_types:
            raise RoomPhHvacProperties_FromDictError(valid_types, _input_dict["type"])

        new_prop = cls(host)
        new_prop.id_num = _input_dict.get("id_num", 0)

        for link, kind in (
            ("ventilation_system_id", "Ventilation System"),
            ("hot_water_system_id", "Hot Water System"),
            ("renewable_device_ids", "Renewable Energy Device"),
        ):
            if link in _input_dict:
                raise ValueError(
                    "A {} reference needs its HB Model. Save a standalone HB Room unabridged.".format(kind)
                )
        vent_sys_dict = _input_dict.get("ventilation_system")
        if vent_sys_dict:
            new_prop.set_ventilation_system(PhVentilationSystem.from_dict(vent_sys_dict))

        for htg_sys_dict in _input_dict.get("heating_systems", []):
            htg_sys = PhHeatingSystemBuilder.from_dict(htg_sys_dict)
            new_prop.add_heating_system(htg_sys)

        for heat_pump_sys_dict in _input_dict.get("heat_pump_systems", []):
            heat_pump_sys = PhHeatPumpSystemBuilder.from_dict(heat_pump_sys_dict)
            new_prop.add_heat_pump_system(heat_pump_sys)

        for exhaust_vent_device_dict in _input_dict.get("exhaust_vent_devices", []):
            exhaust_device = PhExhaustDeviceBuilder.from_dict(exhaust_vent_device_dict)
            new_prop.add_exhaust_vent_device(exhaust_device)

        for supportive_device_dict in _input_dict.get("supportive_devices", []):
            supportive_device = PhSupportiveDevice.from_dict(supportive_device_dict)
            new_prop.add_supportive_device(supportive_device)

        for renewable_device_dict in _input_dict.get("renewable_devices", []):
            renewable_device = PhRenewableEnergyDeviceBuilder.from_dict(renewable_device_dict)
            new_prop.add_renewable_device(renewable_device)

        hot_water_sys_dict = _input_dict.get("hot_water_system")
        if hot_water_sys_dict:
            new_prop.set_hot_water_system(PhHotWaterSystem.from_dict(hot_water_sys_dict))

        return new_prop

    def apply_properties_from_dict(self, room_prop_dict, mech_systems, *args, **kwargs):
        # type: (Dict[str, Any], Dict[str, dict[str, Any]], list, dict) -> None
        """Apply properties from a RoomPhHvacPropertiesAbridged dictionary.

        The HB Model loader then sets the Ventilation and Hot Water Systems, which a v2
        abridged dictionary only refers to by 'ventilation_system_id' and
        'hot_water_system_id'. The lookups here serve older direct callers. Renewable
        Energy Devices are found by 'renewable_device_ids' (v2) or the identifiers of
        the embedded 'renewable_devices' (v1); every one must be given.
        """
        self.id_num = room_prop_dict["id_num"]

        # -- Find the identifiers for each of the room's mechanical systems
        vent_sys_dict = room_prop_dict.get("ventilation_system", {}) or {}
        vent_system_id = room_prop_dict.get("ventilation_system_id", vent_sys_dict.get("identifier", None))
        heating_system_ids = [sys.get("identifier") for sys in room_prop_dict.get("heating_systems", [])]
        heat_pump_system_ids = [sys.get("identifier") for sys in room_prop_dict.get("heat_pump_systems", [])]
        exhaust_vent_ids = [sys.get("identifier") for sys in room_prop_dict.get("exhaust_vent_devices", [])]
        supportive_device_ids = [sys.get("identifier") for sys in room_prop_dict.get("supportive_devices", [])]
        if "renewable_device_ids" in room_prop_dict:
            renewable_device_ids = room_prop_dict["renewable_device_ids"]
        else:  # -- Embedded (v1): equal copies of one array on an HB Room are that one array
            renewable_device_ids = []
            for sys in room_prop_dict.get("renewable_devices", []):
                if sys.get("identifier") not in renewable_device_ids:
                    renewable_device_ids.append(sys.get("identifier"))
        if not isinstance(renewable_device_ids, list) or len(set(renewable_device_ids)) != len(renewable_device_ids):
            raise ValueError(
                "An HB Room's 'renewable_device_ids' must be a list naming each device once. Got: {!r}.".format(
                    renewable_device_ids
                )
            )
        hot_water_sys_dict = room_prop_dict.get("hot_water_system", {}) or {}
        hot_water_sys_id = room_prop_dict.get("hot_water_system_id", hot_water_sys_dict.get("identifier", None))

        # -- Pull out the actual mechanical systems from the dictionary and apply them to the Properties
        vent_systems = mech_systems.get("ventilation_systems", {})
        if vent_system_id is not None and vent_system_id not in vent_systems:
            raise ValueError("An HB Room links to Ventilation System {!r}, which is not given.".format(vent_system_id))
        self.set_ventilation_system(vent_systems.get(vent_system_id))

        for sys in (mech_systems.get("heating_systems", {}).get(_id) for _id in heating_system_ids):
            self.add_heating_system(sys)

        for sys in (mech_systems.get("heat_pump_systems", {}).get(_id) for _id in heat_pump_system_ids):
            self.add_heat_pump_system(sys)

        for sys in (mech_systems.get("exhaust_vent_devices", {}).get(_id) for _id in exhaust_vent_ids):
            self.add_exhaust_vent_device(sys)

        for sys in (mech_systems.get("supportive_devices", {}).get(_id) for _id in supportive_device_ids):
            self.add_supportive_device(sys)

        given_renewables = mech_systems.get("renewable_devices", {})
        devices = []
        for _id in renewable_device_ids:
            device = given_renewables.get(_id)
            if not isinstance(device, PhRenewableEnergyDevice) or device.identifier != _id:
                raise ValueError("An HB Room links to Renewable Energy Device {!r}, which is not given.".format(_id))
            devices.append(device)
        self._set_renewable_devices(devices)  # -- The dict lists every device serving this HB Room

        hot_water_systems = mech_systems.get("hot_water_systems", {})
        if hot_water_sys_id is not None and hot_water_sys_id not in hot_water_systems:
            raise ValueError("An HB Room links to Hot Water System {!r}, which is not given.".format(hot_water_sys_id))
        self.set_hot_water_system(hot_water_systems.get(hot_water_sys_id))

        return None

    def __copy__(self, new_host=None, *args, **kwargs):
        # type: (Optional[RoomProperties], list, dict) -> RoomPhHvacProperties
        return self.duplicate(new_host)

    def duplicate(self, new_host=None, *args, **kwargs):
        # type: (Optional[RoomProperties], list, dict) -> RoomPhHvacProperties
        _host = new_host or self._host
        new_obj = RoomPhHvacProperties(_host)
        new_obj.id_num = self.id_num

        # -- Read-only, so shared: the copy is served by the same installation.
        new_obj._ventilation_system = self.ventilation_system

        for htg_sys in self.heating_systems:
            new_obj.add_heating_system(htg_sys.duplicate())

        for heat_pump_sys in self.heat_pump_systems:
            new_obj.add_heat_pump_system(heat_pump_sys.duplicate())

        for exhaust_device in self.exhaust_vent_devices:
            new_obj.add_exhaust_vent_device(exhaust_device.duplicate())

        for supportive_device in self.supportive_devices:
            new_obj.add_supportive_device(supportive_device.duplicate())

        for renewable_device in self.renewable_devices:  # -- Read-only, so shared
            new_obj._renewable_devices[renewable_device.identifier] = renewable_device

        new_obj._hot_water_system = self.hot_water_system  # -- Read-only, so shared

        return new_obj

    def move(self, move_vec3D):
        """Move the Room's HVAC Systems along a vector.

        When used in within Honeybee, this method will most often be triggered as part of a
        larger model-transform. For instance, when triggered during a Room's
        `honeybee.properties._Properties` transform.

        When this method is used on its own, it is best practice to duplicate the
        object before applying this transform since it applies the transform to the object
        directly, rather than returning a new object with the transform applied.

        Args:
            move_vec3D: A Vector3D with the direction and distance to move the ray.
        """
        self._transform_shared_systems("move", move_vec3D)

        # Not Implemented
        # for sys in self._heating_systems:
        #     sys.move(move_vec3D)

        # for sys in self._heat_pump_systems:
        #     sys.move(move_vec3D)

        # for sys in self._exhaust_vent_devices:
        #     sys.move(move_vec3D)

        # for sys in self._supportive_devices:
        #     sys.move(move_vec3D)

        # for sys in self._renewable_devices:
        #     sys.move(move_vec3D)

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        """Rotate the Room's HVAC Systems by a certain angle around an axis and origin.

        When used in within Honeybee, this method will most often be triggered as part of a
        larger model-transform. For instance, when triggered during a Room's
        `honeybee.properties._Properties` transform.

        When this method is used on its own, it is best practice to duplicate the
        object before applying this transform since it applies the transform to the object
        directly, rather than returning a new object with the transform applied.

        Right hand rule applies:
        If axis has a positive orientation, rotation will be clockwise.
        If axis has a negative orientation, rotation will be counterclockwise.

        Args:
            axis_vec3D: A Vector3D axis representing the axis of rotation.
            angle_degrees: An angle for rotation in degrees.
            origin_pt3D: A Point3D for the origin around which the object will be rotated.
        """
        self._transform_shared_systems("rotate", axis_vec3D, angle_degrees, origin_pt3D)

        # Not Implemented
        # for sys in self._heating_systems:
        #     sys.rotate(axis_vec3D, angle_degrees, origin_pt3D)

        # for sys in self._heat_pump_systems:
        #     sys.rotate(axis_vec3D, angle_degrees, origin_pt3D)

        # for sys in self._exhaust_vent_devices:
        #     sys.rotate(axis_vec3D, angle_degrees, origin_pt3D)

        # for sys in self._supportive_devices:
        #     sys.rotate(axis_vec3D, angle_degrees, origin_pt3D)

        # for sys in self._renewable_devices:
        #     sys.rotate(axis_vec3D, angle_degrees, origin_pt3D)

    def rotate_xy(self, angle_degree, origin_pt3D):
        # type: (float, Point3D) -> None
        """Rotate the Room's HVAC Systems counterclockwise in the XY plane by a certain angle.

        When used in within Honeybee, this method will most often be triggered as part of a
        larger model-transform. For instance, when triggered during a Room's
        `honeybee.properties._Properties` transform.

        When this method is used on its own, it is best practice to duplicate the
        object before applying this transform since it applies the transform to the object
        directly, rather than returning a new object with the transform applied.

        Args:
            angle_degree: An angle in degrees.
            origin_pt3D: A Point3D for the origin around which the object will be rotated.
        """
        self._transform_shared_systems("rotate_xy", angle_degree, origin_pt3D)

        # Not Implemented
        # for sys in self._heating_systems:
        #     sys.rotate_xy(angle_degree, origin_pt3D)

        # for sys in self._heat_pump_systems:
        #     sys.rotate_xy(angle_degree, origin_pt3D)

        # for sys in self._exhaust_vent_devices:
        #     sys.rotate_xy(angle_degree, origin_pt3D)

        # for sys in self._supportive_devices:
        #     sys.rotate_xy(angle_degree, origin_pt3D)

        # for sys in self._renewable_devices:
        #     sys.rotate_xy(angle_degree, origin_pt3D)

    def reflect(self, plane):
        # type: (Plane) -> None
        """Reflected the Room's HVAC Systems across a plane with the input normal vector and origin.

        When used in within Honeybee, this method will most often be triggered as part of a
        larger model-transform. For instance, when triggered during a Room's
        `honeybee.properties._Properties` transform.

        When this method is used on its own, it is best practice to duplicate the
        object before applying this transform since it applies the transform to the object
        directly, rather than returning a new object with the transform applied.

        Args:
            plane: A Plane object representing the plane across which the object will be reflected.
        """
        self._transform_shared_systems("reflect", plane.n, plane.o)

        # Not Implemented
        # for sys in self._heating_systems:
        #     sys.reflect(plane.n, plane.o)

        # for sys in self._heat_pump_systems:
        #     sys.reflect(plane.n, plane.o)

        # for sys in self._exhaust_vent_devices:
        #     sys.reflect(plane.n, plane.o)

        # for sys in self._supportive_devices:
        #     sys.reflect(plane.n, plane.o)

        # for sys in self._renewable_devices:
        #     sys.reflect(plane.n, plane.o)

    def scale(self, scale_factor, origin_pt3D=None):
        """Scale the Room's HVAC Systems by a factor from an origin point.

        When used in within Honeybee, this method will most often be triggered as part of a
        larger model-transform. For instance, when triggered during a Room's
        `honeybee.properties._Properties` transform.

        When this method is used on its own, it is best practice to duplicate the
        object before applying this transform since it applies the transform to the object
        directly, rather than returning a new object with the transform applied.

        Args:
            scale_factor: A number representing how much the line segment should be scaled.
            origin_pt3D: A Point3D representing the origin from which to scale.
                If None, it will be scaled from the World origin (0, 0, 0).
        """
        self._transform_shared_systems("scale", scale_factor, origin_pt3D)

        # Not Implemented
        # for sys in self._heating_systems:
        #     sys.scale(scale_factor, origin_pt3D)

        # for sys in self._heat_pump_systems:
        #     sys.scale(scale_factor, origin_pt3D)

        # for sys in self._exhaust_vent_devices:
        #     sys.scale(scale_factor, origin_pt3D)

        # for sys in self._supportive_devices:
        #     sys.scale(scale_factor, origin_pt3D)

        # for sys in self._renewable_devices:
        #     sys.scale(scale_factor, origin_pt3D)

    def __str__(self):
        # type: () -> str
        return "{}(host={!r})".format(self.__class__.__name__, self.host)

    def __repr__(self):
        # type: () -> str
        return str(self)

    def ToString(self):
        # type: () -> str
        return self.__repr__()


# -----------------------------------------------------------------------------
# -- Helper Functions to get HVAC Devices and Properties from HB-Room and HB-Space


def get_ph_hvac_prop_from_room(_room):
    # type: (room.Room) -> RoomPhHvacProperties
    """Get the RoomPhHvacProperties of a HB-Room object."""
    return getattr(_room.properties, "ph_hvac")


def get_ph_hvac_from_space(_space):
    # type: (space.Space) -> Optional[RoomPhHvacProperties]
    """Return the "ph_hvac" Properties of a Honeybee-PH Space's host Room."""
    if not _space.host:
        return None
    return getattr(_space.host.properties, "ph_hvac")


def get_ventilation_system_from_space(_space):
    # type: (space.Space) -> Optional[PhVentilationSystem]
    """Get the Ventilation System from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return None
    return ph_hvac.ventilation_system


def get_exhaust_vent_devices_from_space(_hph_space):
    # type: (space.Space) -> Set[_ExhaustVentilatorBase]
    """Return a set of all the ExhaustVentilators found on a space's host HB Room."""
    hvac_prop_ph = get_ph_hvac_from_space(_hph_space)
    if not hvac_prop_ph:
        return set()
    return hvac_prop_ph.exhaust_vent_devices


def get_heating_systems_from_space(_space):
    # type: (space.Space)-> Set[PhHeatingSystem]
    """Return the Heating Systems from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return set()
    return ph_hvac.heating_systems


def get_heat_pump_systems_from_space(_space):
    # type: (space.Space) -> Set[PhHeatPumpSystem]
    """Return the Heat-Pump Systems from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return set()
    return ph_hvac.heat_pump_systems


def get_supportive_devices_from_space(_hph_space):
    # type: ( space.Space) -> Set[PhSupportiveDevice]
    """Return a set of all the SupportiveDevices found on a space's host HB Room."""
    hvac_prop_ph = get_ph_hvac_from_space(_hph_space)
    if not hvac_prop_ph:
        return set()
    else:
        return hvac_prop_ph.supportive_devices


def get_renewable_devices_from_space(_hph_space):
    # type: (space.Space) -> renewable_devices.HeldRenewableDevices
    """Return a set of all the Renewable Energy Devices found on a space's host HB Room."""
    hvac_prop_ph = get_ph_hvac_from_space(_hph_space)
    if not hvac_prop_ph:
        return renewable_devices.HeldRenewableDevices()
    else:
        return hvac_prop_ph.renewable_devices


def get_hot_water_system_from_space(_space):
    # type: (space.Space) -> Optional[PhHotWaterSystem]
    """Get the Hot Water System from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return None
    return ph_hvac.hot_water_system
