# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""The Thermal Bridges assigned to an HB Room, shared safely between HB Rooms."""

from copy import deepcopy

try:
    from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee.typing import clean_ep_string, valid_ep_string
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge, PhThermalBridgeType
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy_ph:\n\t{}".format(e))

try:
    from honeybee_ph_utils.identifiers import derived_id as _derived_id
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


def _clean_identifier(identifier):
    # type: (Any) -> str
    """Return the identifier as a Thermal Bridge stores it after any number of JSON round trips.

    Cleaning can truncate to a trailing space that the next cleaning strips, so clean to a fixed point.
    """
    cleaned = str(identifier)
    while True:
        again = valid_ep_string(clean_ep_string(cleaned), "Thermal Bridge identifier")
        if again == cleaned:
            return cleaned
        cleaned = again


class _FrozenThermalBridge(PhThermalBridge):
    """A Thermal Bridge held by a ThermalBridgeCollection. Duplicate it to get an editable copy."""

    def __init__(self, source):
        # type: (PhThermalBridge) -> None
        state = dict(source.__dict__)
        state["_identifier"] = _clean_identifier(source.identifier)
        state["_group_type"] = PhThermalBridgeType(source.group_type.value)
        state["_user_data"] = deepcopy(source.user_data)
        self.__dict__.update(state)

    def __setattr__(self, key, value):
        raise AttributeError(
            "A Thermal Bridge in a ThermalBridgeCollection is read-only. Edit thermal_bridge.duplicate() instead."
        )

    def __delattr__(self, key):
        raise AttributeError("A Thermal Bridge in a ThermalBridgeCollection is read-only.")

    @property
    def user_data(self):
        # type: () -> Dict[str, Any]
        """A copy of the user data."""
        return deepcopy(self._user_data)

    @property
    def group_type(self):
        # type: () -> PhThermalBridgeType
        """A copy of the thermal bridge classification type."""
        return PhThermalBridgeType(self._group_type.value)

    def __copy__(self):
        # type: () -> PhThermalBridge
        """Return an editable PhThermalBridge with the same identifier and values."""
        editable = PhThermalBridge(self.identifier, self.geometry)
        editable.id_num = self.id_num
        editable.display_name = self.display_name
        editable.user_data = self.user_data  # -- A copy, and None stays None
        editable.quantity = self.quantity
        editable.group_type = self._group_type.value
        editable.psi_value = self.psi_value
        editable.fRsi_value = self.fRsi_value
        editable.is_interior_pipe = self.is_interior_pipe
        return editable


class ThermalBridgeCollection(object):
    """The set of Thermal Bridges assigned to an HB Room.

    A collection is immutable, so any number of HB Rooms can share one safely: adding
    runs or transforming geometry returns a new collection and never changes the HB
    Rooms that still hold this one. The runs inside are read-only snapshots of their
    inputs. A run's identifier names one physical Thermal Bridge. The collection's
    identifier is derived from the identifiers of its runs, so two collections with the
    same runs always have the same identifier.

    A collection remembers the result of its last transform and of its last prefix, so
    HB Rooms that share it and are moved or copied together share the result too, and
    each run is transformed once instead of once per HB Room. Each memory holds one
    result, which stays alive while this collection does. Neither is written by
    to_dict(), copied by copy.deepcopy() or pickled.

    Arguments:
    ----------
        * bridges (Iterable[PhThermalBridge]): The Thermal Bridges in the set. A run
            given twice is kept once. Two different runs with one identifier raise
            ValueError.
    """

    def __init__(self, bridges=()):
        # type: (Iterable[PhThermalBridge]) -> None
        items = {}  # type: Dict[str, PhThermalBridge]
        for bridge in bridges:
            if not isinstance(bridge, PhThermalBridge):
                raise TypeError("Expected a PhThermalBridge. Got: {!r}.".format(bridge))
            frozen = bridge if isinstance(bridge, _FrozenThermalBridge) else _FrozenThermalBridge(bridge)
            existing = items.setdefault(frozen.identifier, frozen)
            # -- Compare normalized snapshots, so input order and identifier cleaning never matter.
            if existing is not frozen and existing.to_dict() != frozen.to_dict():
                raise ValueError(
                    "Two different Thermal Bridges share the identifier '{}'. Check their geometry and "
                    "values, and recompute every branch that carries them.".format(frozen.identifier)
                )
        self._items = items
        self._identifier = _derived_id("collection", *sorted(items)) if items else None
        self._last_transform = None  # type: Optional[Tuple[str, Tuple[Any, ...], ThermalBridgeCollection]]
        self._last_prefix = None  # type: Optional[Tuple[str, ThermalBridgeCollection]]

    def __getstate__(self):
        # type: () -> Dict[str, Any]
        """Leave the remembered results out of copy.deepcopy() and pickling."""
        state = dict(self.__dict__)
        state["_last_transform"] = None
        state["_last_prefix"] = None
        return state

    def __setstate__(self, state):
        # type: (Dict[str, Any]) -> None
        self._last_transform = None  # -- A pickle made before these entries existed has neither
        self._last_prefix = None
        self.__dict__.update(state)

    # -------------------------------------------------------------------------
    # -- Read access

    @property
    def identifier(self):
        # type: () -> Optional[str]
        """The identifier of this set of runs, or None when it is empty."""
        return self._identifier

    def __len__(self):
        # type: () -> int
        return len(self._items)

    def __bool__(self):
        # type: () -> bool
        return bool(self._items)

    __nonzero__ = __bool__  # IronPython 2.7

    def __iter__(self):
        # type: () -> Iterator[str]
        """Iterate over the run identifiers."""
        return iter(sorted(self._items))

    def __contains__(self, identifier):
        # type: (Any) -> bool
        return _clean_identifier(identifier) in self._items

    def __getitem__(self, identifier):
        # type: (Any) -> PhThermalBridge
        return self._items[_clean_identifier(identifier)]

    def values(self):
        # type: () -> Tuple[PhThermalBridge, ...]
        """The read-only runs, ordered by identifier."""
        return tuple(self._items[key] for key in sorted(self._items))

    def items(self):
        # type: () -> Tuple[Tuple[str, PhThermalBridge], ...]
        """The (identifier, run) pairs, ordered by identifier."""
        return tuple((key, self._items[key]) for key in sorted(self._items))

    # -------------------------------------------------------------------------
    # -- New collections

    def with_added(self, bridges):
        # type: (Iterable[PhThermalBridge] | ThermalBridgeCollection) -> ThermalBridgeCollection
        """Return the collection with the runs added. Return this collection if nothing changes.

        Arguments:
        ----------
            * bridges (Iterable[PhThermalBridge] | ThermalBridgeCollection): The runs to add.

        Returns:
        --------
            * ThermalBridgeCollection: The new set of runs. The HB Rooms holding this
                collection are unchanged.
        """
        if not isinstance(bridges, ThermalBridgeCollection):
            bridges = ThermalBridgeCollection(bridges)
        return self.union((self, bridges))

    def without(self, identifiers):
        # type: (Iterable[Any]) -> ThermalBridgeCollection
        """Return the collection without the named runs. Return this collection if nothing changes.

        Arguments:
        ----------
            * identifiers (Iterable[Any]): The identifiers of the runs to remove. An
                identifier that is not in the collection is ignored.

        Returns:
        --------
            * ThermalBridgeCollection: The remaining runs. The HB Rooms holding this
                collection are unchanged.
        """
        removed = set(_clean_identifier(i) for i in identifiers).intersection(self._items)
        if not removed:
            return self
        return ThermalBridgeCollection(v for k, v in self._items.items() if k not in removed)

    @classmethod
    def union(cls, collections):
        # type: (Iterable[ThermalBridgeCollection]) -> ThermalBridgeCollection
        """Return every distinct run in the collections, reusing an input that already holds them all.

        Arguments:
        ----------
            * collections (Iterable[ThermalBridgeCollection]): The collections to combine.
                Many HB Rooms usually share a few collections; each is read once.

        Returns:
        --------
            * ThermalBridgeCollection: The combined set of runs.
        """
        distinct = []  # type: List[ThermalBridgeCollection]
        seen = set()
        for collection in collections:
            if collection and id(collection) not in seen:
                seen.add(id(collection))
                distinct.append(collection)
        if len(distinct) == 1:
            return distinct[0]
        combined = cls(bridge for collection in distinct for bridge in collection._items.values())
        for collection in distinct:
            if collection.identifier == combined.identifier:
                return collection
        return combined

    @classmethod
    def for_rooms(cls, rooms):
        # type: (Iterable[Any]) -> ThermalBridgeCollection
        """Return the distinct runs assigned to a group of HB Rooms, such as one Building Segment."""
        return cls.union(room.properties.ph.thermal_bridges for room in rooms)

    def transformed(self, method, *args):
        # type: (str, Any) -> ThermalBridgeCollection
        """Return the collection with a Honeybee geometry transform applied to every run.

        Identifiers are kept: a transform moves the same physical runs. A call with the
        same method and arguments (compared by value) as the last call returns the same
        collection, so HB Rooms transformed together keep sharing one.

        Arguments:
        ----------
            * method (str): One of 'move', 'rotate', 'rotate_xy', 'reflect' or 'scale'.
            * args: The arguments of that PhThermalBridge method.

        Returns:
        --------
            * ThermalBridgeCollection: The transformed runs.
        """
        if method not in ("move", "rotate", "rotate_xy", "reflect", "scale"):
            raise ValueError("Unknown Thermal Bridge transform: '{}'.".format(method))
        if not self:
            return self
        last = self._last_transform
        if last is not None and last[0] == method and last[1] == args:
            return last[2]
        result = ThermalBridgeCollection(getattr(bridge, method)(*args) for bridge in self._items.values())
        self._last_transform = (method, args, result)
        return result

    def prefixed(self, prefix):
        # type: (str) -> ThermalBridgeCollection
        """Return a physical copy of every run, with identifiers derived from the prefix.

        Every HB Room copied with the same prefix derives the same run identifiers, so
        runs shared before the copy stay shared after it. A blank prefix keeps the
        identifiers, for a copy that is a design option rather than a second building.
        The same prefix as the last call returns the same collection.

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Rooms.

        Returns:
        --------
            * ThermalBridgeCollection: The copied runs, or this collection for a blank prefix.
        """
        if not isinstance(prefix, _TEXT):
            raise TypeError("Expected a text prefix for Thermal Bridges. Got: {!r}.".format(prefix))
        if not self or not prefix.strip():
            return self
        last = self._last_prefix
        if last is not None and last[0] == prefix:
            return last[1]
        copies = []
        for bridge in self._items.values():
            placed = bridge.duplicate()
            placed.identifier = _derived_id("run", prefix, bridge.identifier)
            copies.append(placed)
        result = ThermalBridgeCollection(copies)
        self._last_prefix = (prefix, result)
        return result

    # -------------------------------------------------------------------------
    # -- Serialization

    def to_dict(self, abridged=False):
        # type: (bool) -> Dict[str, Any]
        """Write the collection with run references (abridged) or complete runs."""
        d = {"identifier": self.identifier}  # type: Dict[str, Any]
        if abridged:
            d["thermal_bridge_ids"] = list(self)
        else:
            d["thermal_bridges"] = [bridge.to_dict() for bridge in self.values()]
        return d

    @classmethod
    def from_dict(cls, _input_dict, definitions=None):
        # type: (Dict[str, Any], Optional[Dict[str, PhThermalBridge]]) -> ThermalBridgeCollection
        """Load a collection with complete runs, or resolve run references against a Model's definitions.

        The stored identifier only links HB Rooms to the collection inside one file.
        The loaded collection derives its identifier from its runs, so a file
        written by another tool need not reproduce the derivation.

        Arguments:
        ----------
            * _input_dict (Dict[str, Any]): A dict written by to_dict().
            * definitions (Optional[Dict[str, PhThermalBridge]]): The Model's runs by
                identifier. Required for an abridged dict.

        Returns:
        --------
            * ThermalBridgeCollection: The loaded collection.
        """
        if "thermal_bridge_ids" in _input_dict:
            keys = _input_dict["thermal_bridge_ids"]
            if "thermal_bridges" in _input_dict or not isinstance(keys, list) or len(set(keys)) != len(keys):
                raise ValueError("Invalid Thermal Bridge references in '{}'.".format(_input_dict.get("identifier")))
            missing = [key for key in keys if key not in (definitions or {})]
            if missing:
                raise ValueError(
                    "Thermal Bridge collection '{}' refers to missing Thermal Bridges: {}.".format(
                        _input_dict.get("identifier"), ", ".join(missing)
                    )
                )
            return cls(definitions[key] for key in keys)  # type: ignore
        runs = [PhThermalBridge.from_dict(d) for d in _input_dict["thermal_bridges"]]
        if len(set(_clean_identifier(r.identifier) for r in runs)) != len(runs):
            raise ValueError("Thermal Bridge collection '{}' repeats a run.".format(_input_dict.get("identifier")))
        return cls(runs)

    def __repr__(self):
        return "ThermalBridgeCollection(identifier={!r}, runs={})".format(self.identifier, len(self))

    def ToString(self):
        return repr(self)
