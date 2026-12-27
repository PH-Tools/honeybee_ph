# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-PH Model Properties."""

try:
    from typing import Any, Dict, List, Optional, Tuple
except ImportError:
    pass  # Python 2.7

try:
    from itertools import izip as zip  # type: ignore
except ImportError:
    pass  # Python3

try:
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee import extensionutil
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph.bldg_segment import BldgSegment, group_hb_rooms_by_bldg_segment, new_read_only_bldg_segment
    from honeybee_ph.foundations import PhFoundation, PhFoundationFactory, distinct_foundations, foundations_for_rooms
    from honeybee_ph.team import ProjectTeam
    from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

try:
    from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
    from honeybee_energy_ph.properties.load.equipment import migrate_legacy_equipment_collections
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy_ph:\n\t{}".format(e))

try:
    from honeybee_ph_utils.format_version import FORMAT_VERSION, read_format_version
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


class ModelPhProperties(object):
    def __init__(self, _host):
        self._host = _host
        self.id_num = 0
        self.team = ProjectTeam()

    @property
    def host(self):
        return self._host

    def __copy__(self, new_host=None):
        # type: (Any) -> ModelPhProperties
        _host = new_host or self._host
        new_properties_obj = ModelPhProperties(_host)
        new_properties_obj.id_num = self.id_num
        new_properties_obj.team = self.team.duplicate()
        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> ModelPhProperties
        return self.__copy__(new_host=new_host)

    def __str__(self):
        return "Model Passive House Properties: [host: {}]".format(self.host.display_name)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return self.__repr__()

    def rooms_by_bldg_segment(self):
        # type: () -> List[Tuple[BldgSegment, List[Any]]]
        """Return each Building Segment with its HB Rooms, in the order the Model's HB Rooms first use them.

        Raises ValueError if two different Building Segments share an identifier.
        """
        return group_hb_rooms_by_bldg_segment(self.host.rooms if self.host else ())

    @property
    def bldg_segments(self):
        # type: () -> List[BldgSegment]
        """The Model's distinct Building Segments, in the order its HB Rooms first use them.

        Raises ValueError if two different Building Segments share an identifier.
        """
        return [segment for segment, _ in self.rooms_by_bldg_segment()]

    @property
    def foundations(self):
        # type: () -> List[PhFoundation]
        """Every distinct Foundation attached to the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different Foundations share an identifier.
        """
        return foundations_for_rooms(self.host.rooms if self.host else ())

    @property
    def thermal_bridges(self):
        # type: () -> ThermalBridgeCollection
        """Every distinct Thermal Bridge assigned to the Model's HB Rooms.

        Raises ValueError if two different runs share an identifier.
        """
        return ThermalBridgeCollection.for_rooms(self.host.rooms if self.host else ())

    def _thermal_bridge_registry(self):
        # type: () -> Tuple[List[ThermalBridgeCollection], ThermalBridgeCollection]
        """Return the Model's distinct collections, one per identifier, and all their runs.

        Raises ValueError if two different runs share an identifier. Two collections
        with one identifier hold the same run identifiers, so once their runs agree
        either can stand for both.
        """
        collections = {}  # type: Dict[str, ThermalBridgeCollection]
        distinct = []  # type: List[ThermalBridgeCollection]
        seen = set()
        for rm in self.host.rooms if self.host else ():
            collection = rm.properties.ph.thermal_bridges
            if collection and id(collection) not in seen:
                seen.add(id(collection))
                distinct.append(collection)
                collections.setdefault(collection.identifier, collection)
        runs = ThermalBridgeCollection.union(distinct)
        return [collections[k] for k in sorted(collections)], runs

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]

        d = {}
        if abridged == False:
            d["type"] = "ModelPhProperties"
        else:
            d["type"] = "ModelPhPropertiesAbridged"

        # -- The Model-level is the authority for the BldgSegments on both paths: the
        # -- 'Abridged' Rooms carry only a 'ph_bldg_segment_id' pointing back at this list.
        d["id_num"] = self.id_num
        d["building_segments"] = [seg.to_dict() for seg in self.bldg_segments]
        d["team"] = self.team.to_dict()

        # -- Each run is written once. Each HB Room refers to one membership list by
        # -- 'thermal_bridge_collection_id'. The union checks that runs sharing an
        # -- identifier match, which also makes equal collection identifiers interchangeable.
        d["format_version"] = FORMAT_VERSION
        rm_collections, runs = self._thermal_bridge_registry()
        d["thermal_bridge_collections"] = [c.to_dict(abridged=True) for c in rm_collections]
        d["thermal_bridges"] = [tb.to_dict() for tb in runs.values()]
        # -- Each Foundation is written once. Each HB Room lists its 'ph_foundation_ids'.
        d["foundations"] = [f.to_dict() for f in self.foundations]

        return {"ph": d}

    @classmethod
    def from_dict(cls, _dict, host):
        # type: (dict[str, Any], Any) -> ModelPhProperties
        # -- Note: HBJSON written before the Issue #73 fix has the two 'type' names
        # -- reversed, so both spellings are accepted here.
        valid_types = ("ModelPhProperties", "ModelPhPropertiesAbridged")
        assert _dict["type"] in valid_types, "Expected one of {}. Got {}.".format(valid_types, _dict["type"])

        new_prop = cls(host)
        new_prop.id_num = _dict.get("id_num", 0)
        new_prop.team = ProjectTeam.from_dict(_dict.get("team", {}))

        return new_prop

    @staticmethod
    def load_properties_from_dict(data):
        # type: (Dict[str, Dict]) -> Tuple[Dict[str, BldgSegment], ProjectTeam]
        """Load the HB-Model .ph properties from an HB-Model dictionary as Python objects.

        Loaded objects include: BldgSegment, Team, ...

        The function is called when re-serializing an HB-Model object from a
        dictionary. It will load honeybee_ph entities as Python objects and returns
        a tuple of dictionaries with all the de-serialized Honeybee-PH objects.

        Arguments:
        ----------
            data: A dictionary representation of an entire honeybee-core Model.
                 Note that this dictionary must have ModelPhProperties
                in order for this method to successfully apply the .ph properties.

                Note: data is an HB-Model dict and .keys() will include:
                [
                    'display_name', 'identifier', 'tolerance',
                    'angle_tolerance', 'rooms', 'type', 'version',
                    'units', 'orphaned_shades', 'properties'
                ]

        Returns:
        --------
            * tuple[dict[str, BldgSegment], ProjectTeam]: The read-only Building Segments
                by identifier, and the project team.
        """
        assert "ph" in data["properties"], "HB-Model Dictionary possesses no ModelPhProperties?"

        ph_dict = data["properties"]["ph"]
        strict = read_format_version(ph_dict) is not None
        bldg_segments_ = {}  # type: Dict[str, BldgSegment]
        for seg_dict in _building_segment_dicts(ph_dict):
            seg = new_read_only_bldg_segment(BldgSegment.from_dict(seg_dict))
            seg_id = seg.identifier
            if strict and (not seg_dict.get("identifier") or seg_id in bldg_segments_):
                raise ValueError(
                    "The HB Model defines Building Segment {!r} twice, or without an identifier.".format(seg_id)
                )
            # -- v1 files may repeat a segment. Equal copies are one segment.
            existing = bldg_segments_.setdefault(seg.identifier, seg)
            if not existing.has_same_configuration(seg):
                raise ValueError(
                    "Two different Building Segments share the identifier {!r} in this HB Model.".format(seg_id)
                )

        # -- 'team' was added in v1.14.0: older HBJSON lacks it
        team_dict = data["properties"]["ph"].get("team", None)
        team = ProjectTeam.from_dict(team_dict) if team_dict is not None else ProjectTeam()

        return bldg_segments_, team

    @staticmethod
    def load_room_thermal_bridges_from_dict(ph_dict, room_ph_dicts):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[ThermalBridgeCollection]
        """Return the Thermal Bridges of each HB Room in a Model 'ph' dict, in HB Room order.

        A v2 file ('format_version': 2) links each HB Room to a Model collection.
        A v1 file stores runs on each Building Segment: every HB Room in the
        segment gets all of them, as one shared collection.

        Arguments:
        ----------
            * ph_dict (Dict[str, Any]): The Model's 'ph' properties dict.
            * room_ph_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph'
                properties dict, or None.

        Returns:
        --------
            * List[ThermalBridgeCollection]: One collection per HB Room.
        """
        if read_format_version(ph_dict) is None:
            return _v1_room_thermal_bridges(ph_dict, room_ph_dicts)
        return _v2_room_thermal_bridges(ph_dict, room_ph_dicts)

    @staticmethod
    def load_room_foundations_from_dict(ph_dict, room_ph_dicts):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[List[PhFoundation]]
        """Return the Foundations of each HB Room in a Model 'ph' dict, in HB Room order.

        A v2 file ('format_version': 2) defines each Foundation once at the Model and
        links each HB Room by 'ph_foundation_ids'. A v1 file embeds full Foundations on
        each HB Room ('ph_foundations', absent before v1.10.0). Either way, each
        identifier becomes one read-only Foundation shared by the HB Rooms that link
        to it, and only by them.

        Arguments:
        ----------
            * ph_dict (Dict[str, Any]): The Model's 'ph' properties dict.
            * room_ph_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph'
                properties dict, or None.

        Returns:
        --------
            * List[List[PhFoundation]]: One list per HB Room.
        """
        if read_format_version(ph_dict) is None:
            return _v1_room_foundations(ph_dict, room_ph_dicts)
        return _v2_room_foundations(ph_dict, room_ph_dicts)

    @staticmethod
    def load_room_bldg_segments_from_dict(ph_dict, room_ph_dicts, bldg_segments):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]], Dict[str, BldgSegment]) -> List[Optional[BldgSegment]]
        """Return the Building Segment of each HB Room in a Model 'ph' dict, in HB Room order.

        Each HB Room links to a Model segment by 'ph_bldg_segment_id'. A link to a
        segment the file does not define raises ValueError: the file lost it. In a v2
        file every HB Room must link, none may embed segment data, and every segment
        must be used.

        A v1 HB Room may also embed a full 'ph_bldg_segment'. It counts as a definition:
        it is used where there is no link, and must agree with the link and with every
        other definition of the same segment. A v1 HB Room with neither keeps its own
        default segment (None here).

        Arguments:
        ----------
            * ph_dict (Dict[str, Any]): The Model's 'ph' properties dict.
            * room_ph_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph'
                properties dict, or None.
            * bldg_segments (Dict[str, BldgSegment]): The Model's segments by identifier.

        Returns:
        --------
            * List[Optional[BldgSegment]]: One per HB Room, or None to keep the default.
        """
        strict = read_format_version(ph_dict) is not None
        if strict:
            _refuse_embedded_bldg_segments(room_ph_dicts)
            room_segment_ids = [rm_dict.get("ph_bldg_segment_id") if rm_dict else None for rm_dict in room_ph_dicts]
        else:
            bldg_segments, room_segment_ids = _v1_embedded_bldg_segments(room_ph_dicts, bldg_segments)
        room_segments = []  # type: List[Optional[BldgSegment]]
        for seg_id in room_segment_ids:
            if seg_id is None:
                if strict:
                    raise ValueError("An HB Room has no 'ph_bldg_segment_id'. Every HB Room needs a Building Segment.")
                room_segments.append(None)
                continue
            if seg_id not in bldg_segments:
                raise ValueError(
                    "An HB Room links to Building Segment {!r}, which this HB Model does not define. The "
                    "program that wrote the file lost it: export the HB Model again.".format(seg_id)
                )
            room_segments.append(bldg_segments[seg_id])
        unused = sorted(set(bldg_segments) - set(s.identifier for s in room_segments if s))
        if strict and unused:
            raise ValueError("No HB Room uses Building Segments: {}.".format(", ".join(unused)))
        return room_segments

    def apply_properties_from_dict(self, data):
        # type: (Dict[str, Any]) -> None
        """Apply the .ph properties of a dictionary to the host Model of this object.

        This method is called when the HB-Model is de-serialized from a dict back into
        a Python object. In an 'Abridged' HBJSON file, all the property information
        is stored at the model level, not at the sub-model object level. In that case,
        this method is used to apply the right property data back onto all the sub-model
        objects (faces, rooms, apertures, etc).

        Arguments:
        ----------
            * data (dict[str, Any]): A dictionary representation of an entire honeybee-core
                Model. Note that this dictionary must have ModelPhProperties
                in order for this method to successfully apply the .ph properties.

                Note: data is an HB-Model dict and .keys() will include:
                [
                    'display_name', 'identifier', 'tolerance',
                    'angle_tolerance', 'rooms', 'type', 'version',
                    'units', 'orphaned_shades', 'properties'
                ]

        Returns:
        --------
            * None
        """
        assert "ph" in data["properties"], "Dictionary possesses no ModelPhProperties?"
        check_links_have_their_model_extension(
            data,
            "ph_hvac",
            (
                "ventilation_system_id",
                "hot_water_system_id",
                "renewable_device_ids",
                "supportive_device_ids",
                "exhaust_vent_device_ids",
                "heating_system_ids",
                "heat_pump_system_ids",
            ),
        )

        # collect lists of .ph property dictionaries at the sub-model level (room, face, etc)
        (
            room_ph_dicts,
            face_ph_dicts,
            shd_ph_dicts,
            ap_ph_dicts,
            dr_ph_dicts,
        ) = extensionutil.model_extension_dicts(data, "ph", [], [], [], [], [])

        # re-build all of the .ph property objects from the HB-Model dict as python objects
        bldg_segments, self.team = self.load_properties_from_dict(data)
        ph_dict = data["properties"]["ph"]
        rm_segments = self.load_room_bldg_segments_from_dict(ph_dict, room_ph_dicts, bldg_segments)
        rm_thermal_bridges = self.load_room_thermal_bridges_from_dict(ph_dict, room_ph_dicts)
        rm_foundations = self.load_room_foundations_from_dict(ph_dict, room_ph_dicts)

        migrate_legacy_equipment_collections(self.host.rooms)

        # apply the .ph properties to all the sub-model objects in the HB-Model
        for room, room_dict in zip(self.host.rooms, room_ph_dicts):
            if not room_dict:
                continue
            room.properties.ph.apply_properties_from_dict(room_dict)
        for room, segment, collection, foundations in zip(
            self.host.rooms, rm_segments, rm_thermal_bridges, rm_foundations
        ):
            if segment is not None:
                room.properties.ph.ph_bldg_segment = segment  # -- Read-only, so all its HB Rooms share it
            room.properties.ph.thermal_bridges = collection
            room.properties.ph.ph_foundations = foundations  # -- Read-only, shared by the HB Rooms linking to it

        apertures = []
        faces = []
        for hb_room in self.host.rooms:
            for face in hb_room.faces:
                faces.append(face)
                for aperture in face.apertures:
                    apertures.append(aperture)
        faces.extend(self.host.orphaned_faces)  # -- After the HB Room Faces, the same order as 'face_ph_dicts'

        for face, face_dict in zip(faces, face_ph_dicts):
            face.properties.ph.apply_properties_from_dict(face_dict)

        for aperture, ap_dict in zip(apertures, ap_ph_dicts):
            aperture.properties.ph.apply_properties_from_dict(ap_dict)

        # -- A Door in HBJSON from before Doors had .ph properties has no dict: it keeps the defaults.
        for door, dr_dict in zip(self.host.doors, dr_ph_dicts):
            if not dr_dict:
                continue
            door.properties.ph.apply_properties_from_dict(dr_dict)

        for shade, shd_dict in zip(self.host.shades, shd_ph_dicts):
            if not shd_dict:
                continue
            shade.properties.ph.apply_properties_from_dict(shd_dict)


def check_links_have_their_model_extension(data, extension, link_keys):
    # type: (Dict[str, Any], str, Tuple[str, ...]) -> None
    """Raise if HB Rooms link to definitions of a Model extension that the HB Model dict lacks.

    Honeybee applies only the extensions a Model dict carries, so links whose Model
    extension is missing would otherwise load as no assignment at all.
    """
    if data.get("properties", {}).get(extension) is not None:
        return
    for rm in data.get("rooms", []):
        rm_ext = (rm.get("properties") or {}).get(extension) or {}
        found = [k for k in link_keys if isinstance(rm_ext, dict) and k in rm_ext]
        if found:
            raise ValueError(
                "HB Room '{}' links to the HB Model's {} by '{}', but the HB Model has no '{}' properties. "
                "The program that wrote the file lost them: export the HB Model again.".format(
                    rm.get("identifier"), extension, found[0], extension
                )
            )


def _building_segment_dicts(ph_dict):
    # type: (Dict[str, Any]) -> List[Dict[str, Any]]
    """Return the Model's Building Segment dicts: 'building_segments', or 'bldg_segments' in a v1 file."""
    if read_format_version(ph_dict) is not None:
        return ph_dict.get("building_segments", [])
    if "building_segments" in ph_dict:
        raise ValueError("This HB Model has 'building_segments' but no 'format_version'.")
    return ph_dict.get("bldg_segments", [])


def _refuse_embedded_bldg_segments(room_ph_dicts):
    # type: (List[Optional[Dict[str, Any]]]) -> None
    """Raise ValueError if an HB Room of a v2 file embeds segment data."""
    if any(rm_dict and "ph_bldg_segment" in rm_dict for rm_dict in room_ph_dicts):
        raise ValueError(
            "An HB Room in an HB Model must link to its Building Segment by 'ph_bldg_segment_id', not embed it."
        )


def _v1_embedded_segment_dict(rm_dict):
    # type: (Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]
    """Return the segment dict a v1 HB Room embeds, or None.

    One with a missing or empty identifier takes the HB Room's link. Without a link its
    'identifier' is None: it is a segment of its own, for this HB Room only.
    """
    seg_dict = (rm_dict or {}).get("ph_bldg_segment")
    if not seg_dict:
        return None
    return dict(seg_dict, identifier=seg_dict.get("identifier") or rm_dict.get("ph_bldg_segment_id") or None)


def _v1_embedded_bldg_segments(room_ph_dicts, bldg_segments):
    # type: (List[Optional[Dict[str, Any]]], Dict[str, BldgSegment]) -> Tuple[Dict[str, BldgSegment], List[Optional[str]]]
    """Add the segments v1 HB Rooms embed to the Model's, and return them with each HB Room's segment identifier.

    Raises ValueError if an HB Room links to one segment and embeds another, or if two
    definitions of one segment differ.
    """
    segments = dict(bldg_segments)
    sources = dict((seg_id, "the HB Model's list") for seg_id in segments)  # -- Where each was first defined
    room_segment_ids = []  # type: List[Optional[str]]
    for i, rm_dict in enumerate(room_ph_dicts):
        link = rm_dict.get("ph_bldg_segment_id") if rm_dict else None
        seg_dict = _v1_embedded_segment_dict(rm_dict)
        if seg_dict is None:
            room_segment_ids.append(link)
            continue
        embedded = new_read_only_bldg_segment(BldgSegment.from_dict(seg_dict))
        if link and link != embedded.identifier:
            raise ValueError(
                "HB Room {} in the file links to Building Segment {!r} but embeds Building Segment {!r}.".format(
                    i, link, embedded.identifier
                )
            )
        # -- Compare loaded segments, so copies that differ only in omitted legacy defaults agree.
        existing = segments.setdefault(embedded.identifier, embedded)
        if not existing.has_same_configuration(embedded):
            raise ValueError(
                "HB Room {} in the file embeds Building Segment {!r} ({!r}), which differs from the one ({!r}) in {}.".format(
                    i,
                    embedded.identifier,
                    embedded.display_name,
                    existing.display_name,
                    sources[embedded.identifier],
                )
            )
        sources.setdefault(embedded.identifier, "HB Room {}".format(i))
        room_segment_ids.append(embedded.identifier)
    return segments, room_segment_ids


def _v1_room_thermal_bridges(ph_dict, room_ph_dicts):
    # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[ThermalBridgeCollection]
    """Give every HB Room all the v1 Thermal Bridges stored on its Building Segment."""
    if "thermal_bridge_collections" in ph_dict or "thermal_bridges" in ph_dict:
        raise ValueError("This HB Model has Model Thermal Bridges but no 'format_version'.")
    for rm_dict in room_ph_dicts:
        if rm_dict and ("thermal_bridge_collection_id" in rm_dict or "thermal_bridge_collection" in rm_dict):
            raise ValueError("This HB Model has HB Room Thermal Bridge links but no 'format_version'.")

    # -- Segment dicts can repeat (Model list and inline HB Rooms). Equal copies are fine.
    segment_dicts = list(_building_segment_dicts(ph_dict))
    room_keys = []  # type: List[Any]
    for rm_dict in room_ph_dicts:
        seg_dict = _v1_embedded_segment_dict(rm_dict)
        if seg_dict is None:
            room_keys.append(rm_dict.get("ph_bldg_segment_id") if rm_dict else None)
            continue
        # -- A segment without any identifier belongs to this HB Room only, so its key equals no other.
        seg_dict["identifier"] = seg_dict["identifier"] or object()
        segment_dicts.append(seg_dict)
        room_keys.append(rm_dict.get("ph_bldg_segment_id") or seg_dict["identifier"])
    collections = {}  # type: Dict[str, ThermalBridgeCollection]
    for seg_dict in segment_dicts:
        seg_id = seg_dict.get("identifier", "")
        runs = seg_dict.get("thermal_bridges") or {}
        collection = ThermalBridgeCollection(PhThermalBridge.from_dict(d) for d in runs.values())
        # -- Compare loaded runs, so copies that differ only in omitted legacy defaults agree.
        existing = collections.setdefault(seg_id, collection)
        if existing is not collection and existing.to_dict() != collection.to_dict():
            raise ValueError(
                "Two Building Segments share identifier {!r} but differ in Thermal Bridges.".format(seg_id)
            )

    return [collections.get(key) or ThermalBridgeCollection() for key in room_keys]


def _v2_room_thermal_bridges(ph_dict, room_ph_dicts):
    # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[ThermalBridgeCollection]
    """Resolve each HB Room's 'thermal_bridge_collection_id' against the Model registry."""
    _refuse_embedded_bldg_segments(room_ph_dicts)
    for seg_dict in _building_segment_dicts(ph_dict):
        if seg_dict.get("thermal_bridges"):
            raise ValueError(
                "Building Segment {!r} stores Thermal Bridges in a format {} file. "
                "Only v1 files store them on segments.".format(seg_dict.get("identifier"), FORMAT_VERSION)
            )

    definitions = {}  # type: Dict[str, PhThermalBridge]
    for tb_dict in ph_dict.get("thermal_bridges", []):
        tb = ThermalBridgeCollection([PhThermalBridge.from_dict(tb_dict)]).values()[0]
        if tb.identifier in definitions:
            raise ValueError("The HB Model defines Thermal Bridge {!r} twice.".format(tb.identifier))
        definitions[tb.identifier] = tb

    collections = {}  # type: Dict[str, ThermalBridgeCollection]
    for row in ph_dict.get("thermal_bridge_collections", []):
        key = row.get("identifier")
        if key in collections or "thermal_bridge_ids" not in row or not row["thermal_bridge_ids"]:
            raise ValueError("Invalid, empty or repeated Thermal Bridge collection {!r}.".format(key))
        collections[key] = ThermalBridgeCollection.from_dict(row, definitions)

    used_runs = set(k for c in collections.values() for k in c)
    unused_runs = sorted(set(definitions) - used_runs)
    if unused_runs:
        raise ValueError("No Thermal Bridge collection uses Thermal Bridges: {}.".format(", ".join(unused_runs)))

    room_collections = []
    used_collections = set()
    for rm_dict in room_ph_dicts:
        if not rm_dict:  # -- An HB Room without PH properties
            room_collections.append(ThermalBridgeCollection())
            continue
        if "thermal_bridge_collection" in rm_dict:
            raise ValueError("An HB Room in an HB Model must link to its Thermal Bridges by collection identifier.")
        if "thermal_bridge_collection_id" not in rm_dict:
            raise ValueError("An HB Room has no 'thermal_bridge_collection_id' (use null for no Thermal Bridges).")
        key = rm_dict["thermal_bridge_collection_id"]
        if key is None:
            room_collections.append(ThermalBridgeCollection())
            continue
        if key not in collections:
            raise ValueError("An HB Room links to a missing Thermal Bridge collection {!r}.".format(key))
        used_collections.add(key)
        room_collections.append(collections[key])
    unused_collections = sorted(set(collections) - used_collections)
    if unused_collections:
        raise ValueError("No HB Room uses Thermal Bridge collections: {}.".format(", ".join(unused_collections)))
    return room_collections


def _v1_room_foundations(ph_dict, room_ph_dicts):
    # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[List[PhFoundation]]
    """Read the full Foundations each v1 HB Room embeds. One identifier is one shared Foundation."""
    if "foundations" in ph_dict:
        raise ValueError("This HB Model has Model Foundations but no 'format_version'.")
    loaded = []  # type: List[Tuple[str, List[PhFoundation]]]
    for i, rm_dict in enumerate(room_ph_dicts):
        rm_dict = rm_dict or {}
        if "ph_foundation_ids" in rm_dict:
            raise ValueError("This HB Model has HB Room Foundation links but no 'format_version'.")
        # -- Compare loaded Foundations, so copies that differ only in omitted legacy defaults agree.
        foundations = [PhFoundationFactory.from_dict(d) for d in rm_dict.get("ph_foundations", [])]
        loaded.append(("HB Room {} in the file".format(i), foundations))

    shared = dict((f.identifier, f.as_read_only()) for f in distinct_foundations(loaded))
    return [_unique([shared[f.identifier] for f in foundations]) for _, foundations in loaded]


def _v2_room_foundations(ph_dict, room_ph_dicts):
    # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[List[PhFoundation]]
    """Resolve each HB Room's 'ph_foundation_ids' against the Model's 'foundations'."""
    definitions = {}  # type: Dict[str, PhFoundation]
    for f_dict in ph_dict.get("foundations", []):
        raw_id = f_dict.get("identifier")
        if not raw_id or not (isinstance(raw_id, str) or _is_unicode(raw_id)):
            raise ValueError("The HB Model defines a Foundation whose identifier is not text: {!r}.".format(raw_id))
        foundation = PhFoundationFactory.from_dict(f_dict).as_read_only()
        if foundation.identifier in definitions:
            raise ValueError(
                "The HB Model defines Foundation {!r} twice, or without an identifier.".format(foundation.identifier)
            )
        definitions[foundation.identifier] = foundation

    room_foundations = []  # type: List[List[PhFoundation]]
    used = set()
    for rm_dict in room_ph_dicts:
        if not rm_dict:  # -- An HB Room without PH properties
            room_foundations.append([])
            continue
        if "ph_foundations" in rm_dict:
            raise ValueError("An HB Room in an HB Model must link to its Foundations by 'ph_foundation_ids'.")
        if "ph_foundation_ids" not in rm_dict:
            raise ValueError("An HB Room has no 'ph_foundation_ids' (use [] for no Foundations).")
        ids = rm_dict["ph_foundation_ids"]
        if not isinstance(ids, list) or not all(isinstance(k, str) or _is_unicode(k) for k in ids):
            raise ValueError(
                "An HB Room's 'ph_foundation_ids' must be a list of Foundation identifiers. Got: {!r}.".format(ids)
            )
        if len(set(ids)) != len(ids):
            raise ValueError("An HB Room links to one Foundation twice: {}.".format(ids))
        missing = [k for k in ids if k not in definitions]
        if missing:
            raise ValueError(
                "An HB Room links to Foundations {}, which this HB Model does not define. The program "
                "that wrote the file lost them: export the HB Model again.".format(missing)
            )
        used.update(ids)
        room_foundations.append([definitions[k] for k in ids])
    unused = sorted(set(definitions) - used)
    if unused:
        raise ValueError("No HB Room uses Foundations: {}.".format(", ".join(unused)))
    return room_foundations


def _unique(items):
    # type: (List[Any]) -> List[Any]
    """Return the items without repeats of the same object, in order."""
    seen = set()
    return [x for x in items if not (id(x) in seen or seen.add(id(x)))]


def _is_unicode(value):
    # type: (Any) -> bool
    """True for a Python 2 unicode string (IronPython reads JSON strings as unicode)."""
    try:
        return isinstance(value, unicode)  # type: ignore # noqa: F821
    except NameError:
        return False
