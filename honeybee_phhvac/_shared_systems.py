# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Identity rules for an HVAC system or device that the HB Rooms it serves share (Ventilation, Hot Water, Heating,
Heat Pumps, Renewables, Supportive Devices, Exhaust Ventilators), and the store of the devices serving one HB Room."""

import uuid
from copy import deepcopy

try:
    from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee_phhvac import _base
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


def check_system_identifier(_system, _system_class, _kind):
    # type: (Any, type, str) -> None
    """Raise if the object is not a _system_class, or its identifier is not nonblank text (or a UUID).

    Arguments:
    ----------
        * _system (Any): The object to check.
        * _system_class (type): The system class it must be, such as PhHotWaterSystem.
        * _kind (str): The system's name in messages, such as 'Hot Water System'.
    """
    if not isinstance(_system, _system_class):
        raise TypeError("Expected a {}. Got: {!r}.".format(_system_class.__name__, _system))
    raw = _system._identifier  # -- Before str(): 1 and "1", or None and "None", must not pass as one
    if isinstance(raw, uuid.UUID):
        return
    if not isinstance(raw, _TEXT) or not raw.strip():
        raise ValueError("A {} needs a nonblank text identifier. Got: {!r}.".format(_kind, raw))


def distinct_systems(_sources, _system_class, _kind, _check_children):
    # type: (Iterable[Tuple[str, Optional[Any]]], type, str, Callable[[Any, str], None]) -> List[Any]
    """Return one system per identifier, in the order the sources first use them.

    The same identifier on several HB Rooms is one installation serving all of them.
    Raise ValueError if two different systems share an identifier, before either is
    chosen. Systems compare by has_same_configuration() (the exporter-assigned 'id_num'
    is not compared). Every system object's children are checked, since a copy can
    serialize equal to its first occurrence yet hold a child its file would drop.

    Arguments:
    ----------
        * _sources (Iterable[Tuple[str, Optional[Any]]]): Each source's name (for messages,
            such as an HB Room's display name) with its system, or None.
        * _system_class (type): The system class, such as PhHotWaterSystem.
        * _kind (str): The system's name in messages, such as 'Hot Water System'.
        * _check_children (Callable[[Any, str], None]): Raises if one system's children conflict.

    Returns:
    --------
        * List[Any]: The distinct systems.
    """
    found = {}  # type: Dict[str, Tuple[Any, str]]
    order = []  # type: List[str]
    checked = []  # type: List[Any] # -- Held, so a generated copy's id is never reused while we run
    for source_name, system in _sources:
        if system is None:
            continue
        check_system_identifier(system, _system_class, _kind)
        if not any(system is c for c in checked):  # -- A shared object is checked once
            checked.append(system)
            _check_children(system, source_name)
        first = found.get(system.identifier)
        if first is None:
            found[system.identifier] = (system, source_name)
            order.append(system.identifier)
        elif not first[0].has_same_configuration(system):
            raise ValueError(
                "Two different {kind}s share the identifier '{id}': '{a}' on {a_src} and '{b}' on {b_src} "
                "(they differ in: {diff}). A {kind} is one installation. Recompute every branch that carries "
                "it, or give a separate installation its own new {kind}.".format(
                    kind=_kind,
                    id=system.identifier,
                    a=first[0].display_name,
                    a_src=first[1],
                    b=system.display_name,
                    b_src=source_name,
                    diff=differences(first[0], system),
                )
            )
    return [found[k][0] for k in order]


def differences(_a, _b):
    # type: (Any, Any) -> str
    """Name the top-level fields in which two systems' durable dicts differ."""
    if type(_a) is not type(_b):
        return "type ({} and {})".format(type(_a).__name__, type(_b).__name__)
    a, b = _a.durable_dict(), _b.durable_dict()
    return ", ".join(sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))


# -----------------------------------------------------------------------------
# -- Devices: any number serve an HB Room, and none holds equipment with an identity of its own


class SharedDevice(_base._PhHVACBase):
    """Base class for a PH-HVAC device that is one installation, shared read-only by the HB Rooms it serves.

    Attributes:
        KIND (str): The device's name in messages, such as 'Supportive Device'.
        NOUN (str): Its name in code, such as 'supportive_device': an HB Room's 'ph_hvac' has
            supportive_devices, add_supportive_device() and remove_supportive_device(), and HBJSON
            has 'supportive_devices' and 'supportive_device_ids'.
    """

    KIND = ""
    NOUN = ""

    def __lt__(self, other):
        # type: (SharedDevice) -> bool
        return self.identifier < other.identifier

    @classmethod
    def read_only_message(cls):
        # type: () -> str
        """What an in-place edit of a held device raises: how to edit a copy instead."""
        return (
            "This {kind} is read-only: the HB Rooms it serves share it. To change it, edit a copy and "
            "assign it to each of those HB Rooms in its place: dev = device.duplicate(); (edit dev); "
            "ph_hvac.remove_{noun}(device); ph_hvac.add_{noun}(dev). A separate installation needs a "
            "new {kind} with its own identifier.".format(kind=cls.KIND, noun=cls.NOUN)
        )

    @property
    def is_read_only(self):
        # type: () -> bool
        """True for a device held by HB Rooms. duplicate() returns an editable copy."""
        return is_read_only(self)

    def as_read_only(self):
        # type: () -> SharedDevice
        """Return a read-only device that HB Rooms can share: this one if it already is, else a copy.

        The copy keeps the identifier and shares nothing with this device, which stays editable.
        """
        if self.is_read_only:
            return self
        return make_read_only(deepcopy(self), self.read_only_message())

    def durable_dict(self):
        # type: () -> Dict[str, Any]
        """The device's dict: what identity compares."""
        return self.to_dict()

    def has_same_configuration(self, other):
        # type: (SharedDevice) -> bool
        """True if the two devices are the same installation: same type, identifier and settings."""
        if self is other:
            return True
        return type(self) is type(other) and self.durable_dict() == other.durable_dict()

    def prefixed(self, prefix):
        # type: (str) -> SharedDevice
        """Return a new physical installation copied from this one, its identifier derived from the prefix.

        HB Rooms copied with the same prefix derive the same identifier, so a device shared
        before the copy stays shared after it. A blank prefix returns this device: the copy
        is the same installation (a design option, or a label).

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Rooms.

        Returns:
        --------
            * SharedDevice: The new, editable device, or this one for a blank prefix.
        """
        if not isinstance(prefix, _TEXT):
            raise TypeError("Expected a text prefix for a {}. Got: {!r}.".format(self.KIND, prefix))
        if not prefix.strip():
            return self
        new_obj = self.duplicate()
        new_obj.identifier = derived_id(self.NOUN, prefix, self.identifier)
        return new_obj


def _no_children(_device, _source_name):
    # type: (SharedDevice, str) -> None
    """A SharedDevice holds no child equipment (a heat pump's Cooling Params are settings)."""
    return None


def distinct_devices(_sources, _device_class):
    # type: (Iterable[Tuple[str, Optional[Any]]], type) -> List[Any]
    """Return one device of a SharedDevice class per identifier (see distinct_systems)."""
    return distinct_systems(_sources, _device_class, _device_class.KIND, _no_children)


class HeldDevices(frozenset):
    """The read-only set of one kind of device an HB Room holds. Changing it names the methods to use.

    Each kind has its own subclass, which names the kind by its DEVICE_CLASS.
    """

    DEVICE_CLASS = SharedDevice

    def _refuse_change(self, *args, **kwargs):
        raise ReadOnlyError(
            "An HB Room's {noun}s is read-only: the HB Rooms a {kind} serves share it. Use "
            "ph_hvac.add_{noun}(device) and ph_hvac.remove_{noun}(device) instead.".format(
                noun=self.DEVICE_CLASS.NOUN, kind=self.DEVICE_CLASS.KIND
            )
        )

    add = remove = discard = clear = pop = update = _refuse_change
    difference_update = intersection_update = symmetric_difference_update = _refuse_change


class DeviceStore(object):
    """The read-only devices of one kind serving one HB Room, one per identifier.

    Every method that can refuse a device takes the HB Room's name for its message.
    """

    def __init__(self, _held_class):
        # type: (type) -> None
        self._held_class = _held_class  # -- The HeldDevices subclass that view() returns
        self._devices = {}  # type: Dict[str, Any]

    @property
    def device_class(self):
        # type: () -> type
        return self._held_class.DEVICE_CLASS

    def view(self, _room_name):
        # type: (str) -> HeldDevices
        """Return the devices as a read-only set."""
        if any(not d.is_read_only or k != d.identifier for k, d in self._devices.items()):
            # -- copy.deepcopy() of an HB Room copies its devices without their protection. The copies
            # -- belong to the deep copy alone, so protect them in place (HB Rooms copied together keep
            # -- sharing them), keyed by their identifiers as they are now: a copy may be renamed before
            # -- it is protected. Raises, rather than keeping one, if two now share an identifier.
            sources = [("HB Room '{}'".format(_room_name), d) for d in sorted(self._devices.values())]
            devices = distinct_devices(sources, self.device_class)
            message = self.device_class.read_only_message()
            self._devices = dict((d.identifier, make_read_only(d, message)) for d in devices)
        return self._held_class(self._devices.values())

    def add(self, _device, _room_name):
        # type: (Optional[Any], str) -> None
        """Add a device. None adds nothing, an equal device under a held identifier changes nothing, and a
        different one raises ValueError. An editable device is copied."""
        if _device is None:
            return
        check_system_identifier(_device, self.device_class, self.device_class.KIND)
        self.view(_room_name)  # -- Keys follow the identifiers
        held = self._devices.get(_device.identifier)
        if held is None:
            self._devices[_device.identifier] = _device.as_read_only()
            return
        # -- Raises, naming the differing fields, if the two are not one installation.
        distinct_devices(
            [("HB Room '{}'".format(_room_name), held), ("the device added to it", _device)], self.device_class
        )

    def remove(self, _device, _room_name):
        # type: (Any, str) -> None
        """Remove a device, or the one with this identifier. Raises KeyError if it is not held."""
        kind = self.device_class.KIND
        if isinstance(_device, self.device_class):
            key = _device.identifier
        elif isinstance(_device, _TEXT):
            key = _device
        else:
            raise TypeError("Expected a {} or its identifier. Got: {!r}.".format(kind, _device))
        self.view(_room_name)  # -- Keys follow the identifiers
        if key not in self._devices:
            raise KeyError("{} {!r} does not serve HB Room '{}'.".format(kind, key, _room_name))
        del self._devices[key]

    def holding(self, _devices, _room_name):
        # type: (Iterable[Any], str) -> DeviceStore
        """Return a new store of the same kind holding these devices. This one is unchanged, so a caller
        replacing several stores can check them all before it changes any."""
        new = DeviceStore(self._held_class)
        for device in _devices:
            new.add(device, _room_name)
        return new

    def duplicate(self, _room_name):
        # type: (str) -> DeviceStore
        """Return a store of the same devices: they are read-only, so shared."""
        new = DeviceStore(self._held_class)
        new._devices = dict((d.identifier, d) for d in self.view(_room_name))
        return new
