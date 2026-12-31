# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Room Passive-House-HVAC-Equipment Properties."""

try:
    from typing import Any, Callable, Dict, Iterable, List, Optional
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
    from honeybee_phhvac import (
        heat_pumps,
        heating,
        hot_water_system,
        renewable_devices,
        supportive_device,
        ventilation,
    )
    from honeybee_phhvac._shared_systems import DeviceStore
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
    from honeybee_ph_utils.validation import is_text, require_dict, require_int
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


_VALID_ROOM_HVAC_PROP_TYPES = ("RoomPhHvacProperties", "RoomPhHvacPropertiesAbridged")


class RoomPhHvacProperties_FromDictError(Exception):
    def __init__(self, _expected_types, _input_type):
        self.msg = 'Error: Expected type of "{}". Got: {}'.format(_expected_types, _input_type)
        super(RoomPhHvacProperties_FromDictError, self).__init__(self.msg)


# -- The attributes holding a DeviceStore: the systems and devices of which any number may serve an HB Room.
_DEVICE_STORES = (
    "_heating_systems",
    "_heat_pump_systems",
    "_exhaust_vent_devices",
    "_supportive_devices",
    "_renewable_devices",
)


class RoomPhHvacProperties(object):
    def __init__(self, _host):
        # type: (Optional[RoomProperties]) -> None
        self._host = _host
        self.id_num = 0
        self._ventilation_system = None  # type: Optional[PhVentilationSystem] # -- Read-only, shared
        # -- Read-only, shared:
        self._heating_systems = DeviceStore(heating.HeldHeatingSystems)
        self._heat_pump_systems = DeviceStore(heat_pumps.HeldHeatPumpSystems)
        self._exhaust_vent_devices = DeviceStore(ventilation.HeldExhaustVentDevices)
        self._supportive_devices = DeviceStore(supportive_device.HeldSupportiveDevices)
        self._renewable_devices = DeviceStore(renewable_devices.HeldRenewableDevices)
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
        # type: () -> heating.HeldHeatingSystems
        """The read-only Heating Systems (direct electric, boilers, district heat) serving this HB Room.

        HB Rooms served by one system share it. Use add_heating_system() and
        remove_heating_system() to change which systems serve this HB Room. Heat pumps
        are in heat_pump_systems.
        """
        return self._heating_systems.view(self._host_name())

    @property
    def heat_pump_systems(self):
        # type: () -> heat_pumps.HeldHeatPumpSystems
        """The read-only Heat Pump Systems (heating, cooling or both) serving this HB Room.

        HB Rooms served by one system share it. Use add_heat_pump_system() and
        remove_heat_pump_system() to change which systems serve this HB Room.
        """
        return self._heat_pump_systems.view(self._host_name())

    @property
    def exhaust_vent_devices(self):
        # type: () -> ventilation.HeldExhaustVentDevices
        """The read-only Exhaust Ventilators (dryers, kitchen hoods, user-defined fans) serving this HB Room.

        HB Rooms served by one device share it. Use add_exhaust_vent_device() and
        remove_exhaust_vent_device() to change which devices serve this HB Room.
        """
        return self._exhaust_vent_devices.view(self._host_name())

    @property
    def supportive_devices(self):
        # type: () -> supportive_device.HeldSupportiveDevices
        """The read-only Supportive Devices (pumps, fans, auxiliary loads) serving this HB Room.

        HB Rooms served by one device share it. Use add_supportive_device() and
        remove_supportive_device() to change which devices serve this HB Room.
        """
        return self._supportive_devices.view(self._host_name())

    @property
    def renewable_devices(self):
        # type: () -> renewable_devices.HeldRenewableDevices
        """The read-only Renewable Energy Devices (PV arrays) serving this HB Room.

        HB Rooms served by one array share it. Use add_renewable_device() and
        remove_renewable_device() to change which arrays serve this HB Room.
        """
        return self._renewable_devices.view(self._host_name())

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

        Heating and Heat Pump Systems and Exhaust, Supportive and Renewable Energy Devices hold
        no geometry, so they stay as they are.

        Identifiers are kept, so HB Rooms transformed together still link to one system when saved.
        """
        if self.ventilation_system is not None:
            moved = getattr(self.ventilation_system, method)(*args)
            self._ventilation_system = make_read_only(moved, ventilation.READ_ONLY_MESSAGE)
        if self.hot_water_system is not None:
            moved = getattr(self.hot_water_system, method)(*args)
            self._hot_water_system = make_read_only(moved, hot_water_system.READ_ONLY_MESSAGE)

    def _new_device_stores(self, _devices_for):
        # type: (Callable[[DeviceStore], Iterable[Any]]) -> Dict[str, DeviceStore]
        """Return a new store of each kind, holding the devices _devices_for(this HB Room's store) gives.

        This HB Room is unchanged, so every kind is checked before _set_device_stores() replaces any.
        """
        stores = {}
        for name in _DEVICE_STORES:
            store = getattr(self, name)
            stores[name] = store.holding(_devices_for(store), self._host_name())
        return stores

    def _set_device_stores(self, _stores):
        # type: (Dict[str, DeviceStore]) -> None
        for name in _DEVICE_STORES:
            setattr(self, name, _stores[name])

    def add_prefix(self, prefix):
        # type: (str) -> None
        """Make this HB Room's Ventilation, Hot Water, Heating and Heat Pump Systems and its Exhaust,
        Supportive and Renewable Energy Devices new physical installations, named by the prefix.

        Called by Honeybee's Room.add_prefix. Every HB Room copied with the same prefix
        derives the same new identifiers, so a system shared before the copy stays shared
        after it. A blank prefix keeps the system.

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Room.
        """
        # -- Every device is copied and checked before anything on this HB Room changes.
        stores = self._new_device_stores(
            lambda store: [d.prefixed(prefix) for d in sorted(store.view(self._host_name()))]
        )
        if self.ventilation_system is not None:
            self.set_ventilation_system(self.ventilation_system.prefixed(prefix))
        if self.hot_water_system is not None:
            self.set_hot_water_system(self.hot_water_system.prefixed(prefix))
        self._set_device_stores(stores)

    def add_heating_system(self, _heating_system):
        # type: (Optional[PhHeatingSystem]) -> None
        """Add a Heating System serving this HB Room. None adds nothing.

        Shared, copied and refused as add_supportive_device() does.
        """
        self._heating_systems.add(_heating_system, self._host_name())

    def remove_heating_system(self, _heating_system):
        # type: (Any) -> None
        """Stop a Heating System (or the one with this identifier) serving this HB Room.

        The system keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        self._heating_systems.remove(_heating_system, self._host_name())

    def add_heat_pump_system(self, _heat_pump_system):
        # type: (Optional[PhHeatPumpSystem]) -> None
        """Add a Heat Pump System serving this HB Room. None adds nothing.

        Shared, copied and refused as add_supportive_device() does.
        """
        self._heat_pump_systems.add(_heat_pump_system, self._host_name())

    def remove_heat_pump_system(self, _heat_pump_system):
        # type: (Any) -> None
        """Stop a Heat Pump System (or the one with this identifier) serving this HB Room.

        The system keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        self._heat_pump_systems.remove(_heat_pump_system, self._host_name())

    def add_exhaust_vent_device(self, _exhaust_vent_device):
        # type: (Optional[_ExhaustVentilatorBase]) -> None
        """Add an Exhaust Ventilator serving this HB Room. None adds nothing.

        Shared, copied and refused as add_supportive_device() does.
        """
        self._exhaust_vent_devices.add(_exhaust_vent_device, self._host_name())

    def remove_exhaust_vent_device(self, _exhaust_vent_device):
        # type: (Any) -> None
        """Stop an Exhaust Ventilator (or the one with this identifier) serving this HB Room.

        The device keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        self._exhaust_vent_devices.remove(_exhaust_vent_device, self._host_name())

    def add_supportive_device(self, _supportive_device):
        # type: (Optional[PhSupportiveDevice]) -> None
        """Add a Supportive Device serving this HB Room. None adds nothing.

        An editable device is copied, so later edits to it never reach this HB Room. Assign
        the same device (or a read-only one) to every HB Room it serves. Adding an equal
        device again changes nothing; a different device under a stored identifier is refused.
        """
        self._supportive_devices.add(_supportive_device, self._host_name())

    def remove_supportive_device(self, _supportive_device):
        # type: (Any) -> None
        """Stop a Supportive Device (or the one with this identifier) serving this HB Room.

        The device keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        self._supportive_devices.remove(_supportive_device, self._host_name())

    def add_renewable_device(self, _renewable_device):
        # type: (Optional[PhRenewableEnergyDevice]) -> None
        """Add a Renewable Energy Device (PV array) serving this HB Room. None adds nothing.

        Shared, copied and refused as add_supportive_device() does.
        """
        self._renewable_devices.add(_renewable_device, self._host_name())

    def remove_renewable_device(self, _renewable_device):
        # type: (Any) -> None
        """Stop a Renewable Energy Device (or the one with this identifier) serving this HB Room.

        The device keeps serving any other HB Room. Raises KeyError if it does not serve this one.
        """
        self._renewable_devices.remove(_renewable_device, self._host_name())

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
        self._set_device_stores(self._new_device_stores(lambda store: []))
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

        if abridged:
            # -- Resolved against the Model's 'heating_systems', 'heat_pump_systems', 'exhaust_vent_devices',
            # -- 'supportive_devices' and 'renewable_devices'
            d["heating_system_ids"] = sorted(system.identifier for system in self.heating_systems)
            d["heat_pump_system_ids"] = sorted(system.identifier for system in self.heat_pump_systems)
            d["exhaust_vent_device_ids"] = sorted(device.identifier for device in self.exhaust_vent_devices)
            d["supportive_device_ids"] = sorted(device.identifier for device in self.supportive_devices)
            d["renewable_device_ids"] = sorted(device.identifier for device in self.renewable_devices)
        else:
            d["heating_systems"] = [system.to_dict() for system in sorted(self.heating_systems)]
            d["heat_pump_systems"] = [system.to_dict() for system in sorted(self.heat_pump_systems)]
            d["exhaust_vent_devices"] = [device.to_dict() for device in sorted(self.exhaust_vent_devices)]
            d["supportive_devices"] = [device.to_dict() for device in sorted(self.supportive_devices)]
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
        new_prop.id_num = require_int(_input_dict["id_num"], "id_num") if "id_num" in _input_dict else 0

        for link, kind in (
            ("ventilation_system_id", "Ventilation System"),
            ("hot_water_system_id", "Hot Water System"),
            ("heating_system_ids", "Heating System"),
            ("heat_pump_system_ids", "Heat Pump System"),
            ("exhaust_vent_device_ids", "Exhaust Ventilator"),
            ("supportive_device_ids", "Supportive Device"),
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
            new_prop.add_heating_system(PhHeatingSystemBuilder.from_dict(htg_sys_dict))

        for heat_pump_sys_dict in _input_dict.get("heat_pump_systems", []):
            new_prop.add_heat_pump_system(PhHeatPumpSystemBuilder.from_dict(heat_pump_sys_dict))

        for exhaust_vent_device_dict in _input_dict.get("exhaust_vent_devices", []):
            exhaust_device = PhExhaustDeviceBuilder.from_dict(exhaust_vent_device_dict)
            new_prop.add_exhaust_vent_device(exhaust_device)

        for supportive_device_dict in _input_dict.get("supportive_devices", []):
            new_prop.add_supportive_device(PhSupportiveDevice.from_dict(supportive_device_dict))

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
        'hot_water_system_id'. The lookups here serve older direct callers. Heating and Heat
        Pump Systems and Exhaust, Supportive and Renewable Energy Devices are found by
        'heating_system_ids', 'heat_pump_system_ids', 'exhaust_vent_device_ids',
        'supportive_device_ids' and 'renewable_device_ids' (v2) or the identifiers of the
        embedded ones (v1); every one must be given. All validations run before any
        attribute on this object is mutated.
        """
        require_dict(room_prop_dict, "RoomPhHvacProperties")
        if "type" in room_prop_dict and room_prop_dict["type"] not in _VALID_ROOM_HVAC_PROP_TYPES:
            raise ValueError(
                "Expected one of {}. Got {!r}.".format(_VALID_ROOM_HVAC_PROP_TYPES, room_prop_dict["type"])
            )
        require_dict(mech_systems, "mech_systems")

        id_num = require_int(room_prop_dict["id_num"], "id_num") if "id_num" in room_prop_dict else 0

        # -- The dict lists every device serving this HB Room, so they replace any it had. All are
        # -- checked before anything on this HB Room changes.
        stores = self._new_device_stores(
            lambda store: _linked_devices(store.device_class, room_prop_dict, mech_systems)
        )

        vent_system_id = _single_system_identifier(
            room_prop_dict, "ventilation_system_id", "ventilation_system", "Ventilation System"
        )
        hot_water_sys_id = _single_system_identifier(
            room_prop_dict, "hot_water_system_id", "hot_water_system", "Hot Water System"
        )

        # -- Validate and prepare single systems before mutating any attribute on self.
        vent_systems = mech_systems.get("ventilation_systems", {})
        if not isinstance(vent_systems, dict):
            raise ValueError("Expected dict for 'ventilation_systems'. Got: {!r}.".format(vent_systems))
        resolved_vent = None  # type: Optional[PhVentilationSystem]
        if vent_system_id is not None:
            if vent_system_id not in vent_systems:
                raise ValueError(
                    "An HB Room links to Ventilation System {!r}, which is not given.".format(vent_system_id)
                )
            candidate_vent = vent_systems[vent_system_id]
            if not isinstance(candidate_vent, PhVentilationSystem):
                raise ValueError(
                    "An HB Room links to Ventilation System {!r}, which is not given.".format(vent_system_id)
                )
            ventilation.check_ventilation_system_identifier(candidate_vent)
            resolved_vent = candidate_vent.as_read_only()

        hot_water_systems = mech_systems.get("hot_water_systems", {})
        if not isinstance(hot_water_systems, dict):
            raise ValueError("Expected dict for 'hot_water_systems'. Got: {!r}.".format(hot_water_systems))
        resolved_hw = None  # type: Optional[PhHotWaterSystem]
        if hot_water_sys_id is not None:
            if hot_water_sys_id not in hot_water_systems:
                raise ValueError(
                    "An HB Room links to Hot Water System {!r}, which is not given.".format(hot_water_sys_id)
                )
            candidate_hw = hot_water_systems[hot_water_sys_id]
            if not isinstance(candidate_hw, PhHotWaterSystem):
                raise ValueError(
                    "An HB Room links to Hot Water System {!r}, which is not given.".format(hot_water_sys_id)
                )
            hot_water_system.check_hot_water_system(candidate_hw, "HB Room '{}'".format(self._host_name()))
            resolved_hw = candidate_hw.as_read_only()

        # -- Commit all validated updates together.
        self.id_num = id_num
        self._ventilation_system = resolved_vent
        self._hot_water_system = resolved_hw
        self._set_device_stores(stores)

        return None

    def _copy_applied_properties_from(self, other):
        # type: (RoomPhHvacProperties) -> None
        """Copy preflight-validated Room PH-HVAC properties from a staged RoomPhHvacProperties instance."""
        self.id_num = other.id_num
        self._ventilation_system = other._ventilation_system
        self._hot_water_system = other._hot_water_system
        for name in _DEVICE_STORES:
            setattr(self, name, getattr(other, name))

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

        new_obj._set_device_stores(
            dict((name, getattr(self, name).duplicate(self._host_name())) for name in _DEVICE_STORES)
        )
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


def _single_system_identifier(room_prop_dict, link_key, inline_key, kind):
    # type: (Dict[str, Any], str, str, str) -> Optional[str]
    """Return the validated identifier for a single-system category from link_key or inline_key."""
    if link_key in room_prop_dict and inline_key in room_prop_dict:
        raise ValueError("An HB Room has both '{}' and '{}'. Use one of them.".format(link_key, inline_key))
    if link_key in room_prop_dict:
        sys_id = room_prop_dict[link_key]
    else:
        embedded = room_prop_dict.get(inline_key)
        if embedded is None:
            return None
        if not isinstance(embedded, dict):
            raise ValueError("An HB Room's '{}' must be a dict or null. Got: {!r}.".format(inline_key, embedded))
        sys_id = embedded.get("identifier")
    if sys_id is not None and not is_text(sys_id):
        raise ValueError("An HB Room's '{}' must be a {} identifier or null. Got: {!r}.".format(link_key, kind, sys_id))
    return sys_id


def _linked_devices(_device_class, _room_prop_dict, _mech_systems):
    # type: (type, Dict[str, Any], Dict[str, Dict[str, Any]]) -> List[Any]
    """Return the given devices of one SharedDevice class that an HB Room's 'ph_hvac' dict names, in order."""
    key, link_key = _device_class.NOUN + "s", _device_class.NOUN + "_ids"
    if link_key in _room_prop_dict:
        if key in _room_prop_dict:
            raise ValueError("An HB Room has both '{}' and '{}'. Use one of them.".format(link_key, key))
        identifiers = _room_prop_dict[link_key]
    else:  # -- Embedded (v1): equal copies of one device on an HB Room are that one device
        raw_embedded = _room_prop_dict.get(key)
        if raw_embedded is None:
            raw_embedded = []
        if not isinstance(raw_embedded, list):
            raise ValueError("An HB Room's '{}' must be a list. Got: {!r}.".format(key, raw_embedded))
        identifiers = []
        for device_dict in raw_embedded:
            if not isinstance(device_dict, dict):
                raise ValueError("An HB Room's '{}' entry must be a dict. Got: {!r}.".format(key, device_dict))
            dev_id = device_dict.get("identifier")
            if dev_id not in identifiers:
                identifiers.append(dev_id)
    if (
        not isinstance(identifiers, list)
        or not all(is_text(identifier) for identifier in identifiers)
        or len(set(identifiers)) != len(identifiers)
    ):
        raise ValueError(
            "An HB Room's '{}' must be a list naming each device once. Got: {!r}.".format(link_key, identifiers)
        )
    given = _mech_systems.get(key, {})
    if not isinstance(given, dict):
        raise ValueError("Expected dict for '{}'. Got: {!r}.".format(key, given))
    devices = []
    for identifier in identifiers:
        device = given.get(identifier)
        if not isinstance(device, _device_class) or device.identifier != identifier:
            raise ValueError("An HB Room links to {} {!r}, which is not given.".format(_device_class.KIND, identifier))
        devices.append(device)
    return devices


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
    # type: (space.Space) -> ventilation.HeldExhaustVentDevices
    """Return a set of all the ExhaustVentilators found on a space's host HB Room."""
    hvac_prop_ph = get_ph_hvac_from_space(_hph_space)
    if not hvac_prop_ph:
        return ventilation.HeldExhaustVentDevices()
    return hvac_prop_ph.exhaust_vent_devices


def get_heating_systems_from_space(_space):
    # type: (space.Space) -> heating.HeldHeatingSystems
    """Return the Heating Systems from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return heating.HeldHeatingSystems()
    return ph_hvac.heating_systems


def get_heat_pump_systems_from_space(_space):
    # type: (space.Space) -> heat_pumps.HeldHeatPumpSystems
    """Return the Heat-Pump Systems from a Honeybee-PH Space."""
    ph_hvac = get_ph_hvac_from_space(_space)
    if not ph_hvac:
        return heat_pumps.HeldHeatPumpSystems()
    return ph_hvac.heat_pump_systems


def get_supportive_devices_from_space(_hph_space):
    # type: (space.Space) -> supportive_device.HeldSupportiveDevices
    """Return a set of all the SupportiveDevices found on a space's host HB Room."""
    hvac_prop_ph = get_ph_hvac_from_space(_hph_space)
    if not hvac_prop_ph:
        return supportive_device.HeldSupportiveDevices()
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
