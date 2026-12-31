# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-Room Passive House (PH) Properties."""

try:
    from typing import Any, Dict, Iterable, List, Optional, Tuple, Union
except ImportError:
    pass  # Python2.7

try:
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee import room
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph import bldg_segment, foundations, space
    from honeybee_ph.bldg_segment import BldgSegment, new_read_only_bldg_segment
    from honeybee_ph.foundations import PhFoundation, PhFoundationFactory, distinct_foundations
    from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

try:
    from honeybee_ph_utils import enumerables
    from honeybee_ph_utils.read_only import ReadOnlyList, make_read_only
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))

try:
    from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
    from honeybee_energy_ph.properties.load.equipment import migrate_legacy_equipment_collections
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy_ph:\n\t{}".format(e))

"""
room.Room
    ├─ properties: RoomProperties
        ├─ energy: RoomEnergyProperties
        ├─ ph: RoomPhProperties
            ├─ spaces: List[space.RoomPhProperties]    
                ├─ properties: SpaceProperties
                    ├─ ph: SpacePhProperties
                    ├─ energy: SpaceEnergyProperties
                    ├─...
        ├─ ph_hvac: RoomPhHvacProperties
        ├─ ...
"""

# -----------------------------------------------------------------------------


class PhSpecificHeatCapacity(enumerables.CustomEnum):
    allowed = (
        "1-LIGHTWEIGHT",
        "2-MIXED",
        "3-MASSIVE",
        "4",
        "5",
        "6-USER_DEFINED",
    )
    _placeholders = ("4", "5")

    def __init__(self, _value=1):
        # type: (Union[str, int]) -> None
        super(PhSpecificHeatCapacity, self).__init__(_value)


# -----------------------------------------------------------------------------


class RoomPhProperties(object):
    def __init__(self, _host):
        # type: (Optional[room.Room]) -> None
        self._host = _host
        self.id_num = 0
        self._spaces = list()  # type: List[space.Space]
        self._ph_bldg_segment = None  # type: Optional[BldgSegment] # -- The default is made on first use
        self._thermal_bridges = ThermalBridgeCollection()
        self._ph_foundations = ()  # type: Tuple[PhFoundation, ...] # -- Read-only, shared with other HB Rooms
        self.specific_heat_capacity = PhSpecificHeatCapacity("1-LIGHTWEIGHT")
        self.specific_heat_capacity_wh_m2k = None  # type: None | int

    @property
    def ph_bldg_segment(self):
        # type: () -> BldgSegment
        """The read-only Building Segment of this HB Room, shared by every HB Room in its group.

        To change it, assign an edited copy to every HB Room of the group:
        seg = ph.ph_bldg_segment.duplicate(); seg.num_dwelling_units = 4; ph.ph_bldg_segment = seg

        An HB Room never assigned one has its own default Building Segment.
        """
        if self._ph_bldg_segment is None:
            self._ph_bldg_segment = new_read_only_bldg_segment()
        elif not self._ph_bldg_segment.is_read_only:
            # -- copy.deepcopy() of an HB Room copies the segment without its protection. The copy
            # -- belongs to the deep copy alone, so protect it in place: HB Rooms copied together
            # -- keep sharing it.
            self._ph_bldg_segment = make_read_only(self._ph_bldg_segment, bldg_segment.READ_ONLY_MESSAGE)
        return self._ph_bldg_segment

    @ph_bldg_segment.setter
    def ph_bldg_segment(self, segment):
        # type: (BldgSegment) -> None
        if not isinstance(segment, BldgSegment):
            raise TypeError(
                "Assign a BldgSegment to an HB Room. Every HB Room belongs to a Building Segment. "
                "Got: {!r}.".format(segment)
            )
        # -- An editable segment is copied, so later edits to it never reach this HB Room.
        self._ph_bldg_segment = segment.as_read_only()

    @property
    def thermal_bridges(self):
        # type: () -> ThermalBridgeCollection
        """The Thermal Bridges assigned to this HB Room. Any number of HB Rooms can share one collection.

        A collection never changes. To add runs, assign a new one:
        ph.thermal_bridges = ph.thermal_bridges.with_added(runs)
        """
        return self._thermal_bridges

    @thermal_bridges.setter
    def thermal_bridges(self, collection):
        # type: (ThermalBridgeCollection) -> None
        if not isinstance(collection, ThermalBridgeCollection):
            raise TypeError(
                "Assign a ThermalBridgeCollection to an HB Room, for example "
                "ph.thermal_bridges = ph.thermal_bridges.with_added(runs). Got: {!r}.".format(collection)
            )
        self._thermal_bridges = collection

    @property
    def spaces(self):
        # type: () -> List[space.Space]
        return self._spaces

    @property
    def total_space_floor_area(self):
        # type: () -> float
        """The total unweighted floor-area of all spaces hosted by the honeybee-Room."""
        return sum((sp.floor_area for sp in self.spaces))

    @property
    def host(self):
        return self._host

    @property
    def ph_foundations(self):
        # type: () -> List[PhFoundation]
        """The read-only Foundations (ground interfaces) attached to this HB Room, in the order added.

        A Foundation attached to several HB Rooms is one ground interface, shared by all of
        them and counted once. Change the list with add_foundation(), remove_foundation(), or
        by assigning a new list: ph.ph_foundations = [...].
        """
        return ReadOnlyList(self._held_foundations(), _FOUNDATIONS_LIST_MESSAGE)

    def _held_foundations(self):
        # type: () -> Tuple[PhFoundation, ...]
        """The HB Room's Foundations, read-only again after copy.deepcopy(), which copies them without protection.

        The copies belong to the deep copy alone, so they are protected in place: HB Rooms
        copied together keep sharing them.
        """
        if not all(f.is_read_only for f in self._ph_foundations):
            self._ph_foundations = tuple(make_read_only(f, foundations.READ_ONLY_MESSAGE) for f in self._ph_foundations)
        return self._ph_foundations

    @ph_foundations.setter
    def ph_foundations(self, foundations):
        # type: (Iterable[PhFoundation]) -> None
        """Replace this HB Room's Foundations. Editable ones are copied, never frozen or shared.

        Raises ValueError if two different Foundations share an identifier; an equal
        repeat is kept once.
        """
        foundations = distinct_foundations([(self._host_label(), [f for f in foundations if f is not None])])
        self._ph_foundations = tuple(f.as_read_only() for f in foundations)

    def __copy__(self, new_host=None):
        # type: (Any, bool) -> RoomPhProperties
        return self.duplicate(new_host=new_host, include_spaces=True)

    def duplicate(self, new_host=None, include_spaces=True):
        # type: (Any, bool) -> RoomPhProperties
        _host = new_host or self._host
        new_obj = RoomPhProperties(_host)
        new_obj.id_num = self.id_num
        new_obj.specific_heat_capacity = PhSpecificHeatCapacity(self.specific_heat_capacity.value)
        new_obj.specific_heat_capacity_wh_m2k = self.specific_heat_capacity_wh_m2k

        if include_spaces:
            for sp in self._spaces:
                new_obj._spaces.append(sp.duplicate(_host))

        # -- Read-only, so shared: the copy stays in the same Building Segment and on the
        # -- same ground interfaces.
        new_obj._ph_bldg_segment = self.ph_bldg_segment
        new_obj._thermal_bridges = self._thermal_bridges
        new_obj._ph_foundations = self._held_foundations()

        return new_obj

    def ToString(self):
        return self.__repr__()

    def __repr__(self):
        return "{}: [host: {}]".format(self.__class__.__name__, self.host)

    def to_dict(self, abridged=False):
        # type: (bool) -> Dict[str, Any]
        d = {}

        d["spaces"] = [sp.to_dict() for sp in self.spaces]
        d["specific_heat_capacity"] = self.specific_heat_capacity.value
        d["specific_heat_capacity_wh_m2k"] = self.specific_heat_capacity_wh_m2k

        if abridged == False:
            d["type"] = "RoomPhProperties"
            d["id_num"] = self.id_num
            d["ph_bldg_segment"] = self.ph_bldg_segment.to_dict()
            d["ph_foundations"] = [f.to_dict() for f in self.ph_foundations]
            d["thermal_bridge_collection"] = self.thermal_bridges.to_dict() if self.thermal_bridges else None
        else:
            d["type"] = "RoomPhPropertiesAbridged"
            d["ph_bldg_segment_id"] = self.ph_bldg_segment.identifier
            # -- Resolved against the Model's 'foundations'
            d["ph_foundation_ids"] = [f.identifier for f in self.ph_foundations]
            # -- Resolved against the Model's 'thermal_bridge_collections'
            d["thermal_bridge_collection_id"] = self.thermal_bridges.identifier

        return {"ph": d}

    @classmethod
    def from_dict(cls, _input_dict, host):
        # type: (Dict[str, Any], Any) -> RoomPhProperties
        assert _input_dict["type"] == "RoomPhProperties", "Expected RoomPhProperties. Got {}.".format(
            _input_dict["type"]
        )

        new_prop = cls(host)
        new_prop.id_num = _input_dict.get("id_num", 0)
        new_prop.specific_heat_capacity = PhSpecificHeatCapacity(
            _input_dict.get("specific_heat_capacity", new_prop.specific_heat_capacity.value)
        )
        new_prop.specific_heat_capacity_wh_m2k = _input_dict.get("specific_heat_capacity_wh_m2k", None)

        # -- A standalone HB Room without a segment (very old files) keeps its own default one.
        if _input_dict.get("ph_bldg_segment") is not None:
            new_prop._ph_bldg_segment = new_read_only_bldg_segment(
                BldgSegment.from_dict(_input_dict["ph_bldg_segment"])
            )
        new_prop.thermal_bridges = thermal_bridges_from_room_dict(_input_dict)

        for sp in (space.Space.from_dict(d, host) for d in _input_dict.get("spaces", [])):
            new_prop.add_new_space(sp)

        if "ph_foundation_ids" in _input_dict:
            raise ValueError("A Foundation reference needs its HB Model. Save a standalone HB Room unabridged.")
        # -- 'ph_foundations' was added in v1.10.0: older HBJSON lacks it
        new_prop.ph_foundations = [PhFoundationFactory.from_dict(d) for d in _input_dict.get("ph_foundations", [])]

        migrate_legacy_equipment_collections([host])

        return new_prop

    def apply_properties_from_dict(self, room_prop_dict, bldg_segments=None):
        # type: (Dict[str, Any], Optional[Dict[str, BldgSegment]]) -> None
        """Apply properties from a RoomPhPropertiesAbridged dictionary.

        The HB Model loader sets the Building Segment, Thermal Bridges and Foundations,
        which the abridged dictionary only refers to by identifier.

        Arguments:
        ----------
            * room_prop_dict (dict): A RoomPhPropertiesAbridged dictionary loaded from
                the room object itself.
            * bldg_segments (Optional[dict[str, BldgSegment]]): For older callers only: the
                Model's segments by identifier, used to resolve 'ph_bldg_segment_id' here.

        Returns:
        --------
            * None
        """
        resolved_segment = None
        seg_id = room_prop_dict.get("ph_bldg_segment_id")
        if bldg_segments is not None and seg_id:
            if seg_id not in bldg_segments:
                raise ValueError("An HB Room links to Building Segment {!r}, which is not given.".format(seg_id))
            resolved_segment = bldg_segments[seg_id]

        specific_heat_capacity = PhSpecificHeatCapacity(
            room_prop_dict.get("specific_heat_capacity", self.specific_heat_capacity.value)
        )
        specific_heat_capacity_wh_m2k = room_prop_dict.get("specific_heat_capacity_wh_m2k", None)

        # -- Rebuild the Spaces hosted on the room
        space_dicts = room_prop_dict.get("spaces", [])
        spaces = [space.Space.from_dict(space_dict, self.host) for space_dict in space_dicts]

        # -- A v1 abridged dict embeds its Foundations. The HB Model loader then replaces
        # -- them with the shared ones; this keeps them for older direct callers.
        foundations_to_add = [
            PhFoundationFactory.from_dict(f_dict) for f_dict in (room_prop_dict.get("ph_foundations") or [])
        ]
        new_foundations = None
        if foundations_to_add:
            combined = distinct_foundations([(self._host_label(), list(self._held_foundations()) + foundations_to_add)])
            new_foundations = tuple(f.as_read_only() for f in combined)

        if resolved_segment is not None:
            self.ph_bldg_segment = resolved_segment
        self.specific_heat_capacity = specific_heat_capacity
        self.specific_heat_capacity_wh_m2k = specific_heat_capacity_wh_m2k
        self._spaces = spaces
        if new_foundations is not None:
            self._ph_foundations = new_foundations

        return None

    def _copy_applied_properties_from(self, other):
        # type: (RoomPhProperties) -> None
        """Copy preflight-validated Room properties from a staged RoomPhProperties instance."""
        self.specific_heat_capacity = other.specific_heat_capacity
        self.specific_heat_capacity_wh_m2k = other.specific_heat_capacity_wh_m2k
        self._spaces = other._spaces

    def add_new_space(self, _new_space):
        # type: (space.Space) -> None
        """Adds a new PH-Space to the RoomProperties collection."""
        if _new_space:
            self._spaces.append(_new_space)

    def add_foundation(self, _ph_foundation):
        # type: (Optional[PhFoundation]) -> None
        """Attach a Foundation (ground interface) to this HB Room. None is ignored.

        An editable Foundation is copied, so later edits to it never reach this HB Room.
        Attaching the same Foundation again changes nothing. A different Foundation with
        an identifier this HB Room already holds raises ValueError: remove the old one first.
        """
        if _ph_foundation is None:
            return
        self.ph_foundations = list(self._held_foundations()) + [_ph_foundation]

    def remove_foundation(self, identifier):
        # type: (str) -> None
        """Detach the Foundation with this identifier from this HB Room. Raises KeyError if it has none."""
        kept = tuple(f for f in self._held_foundations() if f.identifier != identifier)
        if len(kept) == len(self._ph_foundations):
            raise KeyError(
                "{} has no Foundation '{}'. It has: {}.".format(
                    self._host_label(), identifier, [f.identifier for f in self._ph_foundations]
                )
            )
        self._ph_foundations = kept

    def _host_label(self):
        # type: () -> str
        """Name the host HB Room in messages."""
        name = getattr(self.host, "display_name", None)
        return "HB Room '{}'".format(name) if name else "this HB Room"

    def merge_new_space(self, _new_space):
        # type: (space.Space) -> None
        """Try and merge a new Space with the existing Space.

        If there is no existing Space, will set this as the Room's Space.
        """
        try:
            self._spaces[0].add_new_volumes(_new_space.volumes)
        except IndexError:
            self.add_new_space(_new_space)

    def add_prefix(self, prefix):
        # type: (str) -> None
        """Make this HB Room's Thermal Bridges a new physical placement, named by the prefix.

        Called by Honeybee's Room.add_prefix. Every HB Room copied with the same prefix
        derives the same new run identifiers, so runs shared before the copy stay
        shared after it. A blank prefix keeps the identifiers. The Building Segment
        and the Foundations are unchanged: a prefix can be a label only, so a separate
        ground interface needs its own new Foundation.

        Arguments:
        ----------
            * prefix (str): The Honeybee prefix of the copied HB Room.
        """
        self._thermal_bridges = self._thermal_bridges.prefixed(prefix)

    def move(self, moving_vec3D):
        # type: (Vector3D) -> None
        """Move the RoomPhProperties and its Volumes along a vector.

        The Building Segment and the Foundations hold no geometry, so every transform
        keeps them. A Foundation's areas and lengths are absolute SI values: units
        conversion (which scales) must not change them, and after a deliberate scale
        they are recomputed from the new geometry by whoever built them.

        Args:
            moving_vec3D: A Vector3D with the direction and distance to move the ray.
        """
        self._spaces = [space.move(moving_vec3D) for space in self.spaces]
        self._thermal_bridges = self._thermal_bridges.transformed("move", moving_vec3D)

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> None
        """Rotate the RoomPhProperties and its Volumes by a certain angle around an axis_vec3D and origin_pt3D.

        Right hand rule applies:
        If axis_vec3D has a positive orientation, rotation will be clockwise.
        If axis_vec3D has a negative orientation, rotation will be counterclockwise.

        Args:
            axis_vec3D: A Vector3D axis_vec3D representing the axis_vec3D of rotation.
            angle_degrees: An angle for rotation in degrees.
            origin_pt3D: A Point3D for the origin_pt3D around which the object will be rotated.
        """
        self._spaces = [space.rotate(axis_vec3D, angle_degrees, origin_pt3D) for space in self.spaces]
        self._thermal_bridges = self._thermal_bridges.transformed("rotate", axis_vec3D, angle_degrees, origin_pt3D)

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> None
        """Rotate the RoomPhProperties and its Volumes counterclockwise in the XY plane by a certain angle.

        Args:
            angle_degrees: An angle in degrees.
            origin_pt3D: A Point3D for the origin_pt3D around which the object will be rotated.
        """
        self._spaces = [space.rotate_xy(angle_degrees, origin_pt3D) for space in self.spaces]
        self._thermal_bridges = self._thermal_bridges.transformed("rotate_xy", angle_degrees, origin_pt3D)

    def reflect(self, plane):
        # type: (Plane) -> None
        """Reflected the RoomPhProperties and its Volumes across a plane with the input normal vector and origin_pt3D.

        Args:
            plane: A Plane representing the plane across which the object will be reflected.
        """
        self._spaces = [space.reflect(plane.n, plane.o) for space in self.spaces]
        self._thermal_bridges = self._thermal_bridges.transformed("reflect", plane)

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> None
        """Scale the RoomPhProperties and its Volumes by a factor from an origin_pt3D point.

        Args:
            scale_factor: A number representing how much the line segment should be scaled.
            origin_pt3D: A Point3D representing the origin_pt3D from which to scale.
                If None, it will be scaled from the World origin_pt3D (0, 0, 0).
        """
        self._spaces = [space.scale(scale_factor, origin_pt3D) for space in self.spaces]
        self._thermal_bridges = self._thermal_bridges.transformed("scale", scale_factor, origin_pt3D)


_FOUNDATIONS_LIST_MESSAGE = (
    "This list of an HB Room's Foundations is read-only. Use ph.add_foundation(f), "
    "ph.remove_foundation(identifier), or assign a new list: ph.ph_foundations = [...]."
)


def thermal_bridges_from_room_dict(_input_dict):
    # type: (Dict[str, Any]) -> ThermalBridgeCollection
    """Read the Thermal Bridges of a standalone (unabridged) RoomPhProperties dict, v2 or v1.

    A v2 dict carries 'thermal_bridge_collection' (null when empty). A v1 dict
    stores the runs on its Building Segment; they all become this HB Room's.
    """
    if "thermal_bridge_collection_id" in _input_dict:
        raise ValueError(
            "A Thermal Bridge collection reference needs its HB Model. Save a standalone HB Room unabridged."
        )
    v1_runs = (_input_dict.get("ph_bldg_segment") or {}).get("thermal_bridges") or {}
    if "thermal_bridge_collection" not in _input_dict:
        return ThermalBridgeCollection(PhThermalBridge.from_dict(d) for d in v1_runs.values())
    if v1_runs:
        raise ValueError(
            "This HB Room stores Thermal Bridges on both the HB Room and its Building Segment. "
            "Only v1 files store them on the segment."
        )
    collection_dict = _input_dict["thermal_bridge_collection"]
    if collection_dict is None:
        return ThermalBridgeCollection()
    if not isinstance(collection_dict, dict) or "thermal_bridges" not in collection_dict:
        raise ValueError(
            "A standalone HB Room's 'thermal_bridge_collection' must hold its 'thermal_bridges', or be null."
        )
    return ThermalBridgeCollection.from_dict(collection_dict)


def get_ph_prop_from_room(_room):
    # type: (room.Room) -> RoomPhProperties
    """Get the RoomPhProperties of a HB-Room object."""
    return getattr(_room.properties, "ph")
