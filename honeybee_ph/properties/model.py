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
    from honeybee import extensionutil
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph.bldg_segment import BldgSegment
    from honeybee_ph.team import ProjectTeam
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

try:
    from honeybee_energy_ph.properties.load.equipment import migrate_legacy_equipment_collections
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy_ph:\n\t{}".format(e))


class ModelPhProperties(object):
    def __init__(self, _host):
        self._host = _host
        self.id_num = 0
        self.team = ProjectTeam()

    @property
    def host(self):
        return self._host

    @staticmethod
    def _relink_shared_bldg_segments(host):
        # type: (Any) -> None
        """Re-link Rooms on host that carry identical cloned BldgSegments to one shared object."""
        if not host or not hasattr(host, "rooms"):
            return

        seen_segments = {}  # type: Dict[str, BldgSegment]
        seen_dicts = {}  # type: Dict[str, Dict[str, Any]]
        for rm in host.rooms:
            seg = rm.properties.ph.ph_bldg_segment
            if seg is None:
                continue
            seg_id = seg.identifier
            if seg_id in seen_segments:
                if seen_segments[seg_id] is seg:
                    continue
                if seg_id not in seen_dicts:
                    seen_dicts[seg_id] = seen_segments[seg_id].to_dict()
                if seg.to_dict() == seen_dicts[seg_id]:
                    rm.properties.ph.ph_bldg_segment = seen_segments[seg_id]
            else:
                seen_segments[seg_id] = seg

    def __copy__(self, new_host=None):
        # type: (Any) -> ModelPhProperties
        _host = new_host or self._host
        new_properties_obj = ModelPhProperties(_host)
        new_properties_obj.id_num = self.id_num
        new_properties_obj.team = self.team.duplicate()

        if new_host is not None and new_host is not self._host:
            self._relink_shared_bldg_segments(new_host)

        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> ModelPhProperties
        return self.__copy__(new_host=new_host)

    def move(self, moving_vec3D):
        # type: (Vector3D) -> None
        """Re-link shared BldgSegments after the host Model's Rooms have moved.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance moved.

        Returns:
        --------
            * None
        """
        self._relink_shared_bldg_segments(self._host)

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> None
        """Re-link shared BldgSegments after the host Model's Rooms have rotated.

        Arguments:
        ----------
            * axis_vec3D (Vector3D): The axis of rotation.
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which rotation was applied.

        Returns:
        --------
            * None
        """
        self._relink_shared_bldg_segments(self._host)

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> None
        """Re-link shared BldgSegments after the host Model's Rooms have rotated in XY.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which rotation was applied.

        Returns:
        --------
            * None
        """
        self._relink_shared_bldg_segments(self._host)

    def reflect(self, plane):
        # type: (Plane) -> None
        """Re-link shared BldgSegments after the host Model's Rooms have been reflected.

        Arguments:
        ----------
            * plane (Plane): The reflection plane.

        Returns:
        --------
            * None
        """
        self._relink_shared_bldg_segments(self._host)

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> None
        """Re-link shared BldgSegments after the host Model's Rooms have been scaled.

        Arguments:
        ----------
            * scale_factor (float): The scale factor applied.
            * origin_pt3D (Optional[Point3D]): The origin from which scaling was applied.

        Returns:
        --------
            * None
        """
        self._relink_shared_bldg_segments(self._host)

    def __str__(self):
        return "Model Passive House Properties: [host: {}]".format(self.host.display_name)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return self.__repr__()

    def _get_bldg_segment_dicts(self):
        # type: () -> List[Dict[str, Any]]
        """Return a list of all the bldg_segments found on the model's rooms as dicts.
            This is used when writing an 'Abridged' HBJSON file.

        Arguments:
        ----------
            * None

        Returns:
        --------
            * List[Dict[str, Any]]: A list of all the bldg_segments found on the model's
                rooms as dicts.
        """
        if not self.host:
            return []

        # -- Collect all the unique BldgSegments in the Model's Rooms
        ph_bldg_segments = {}  # type: Dict[str, BldgSegment]
        ph_bldg_segment_dicts = {}  # type: Dict[str, Dict[str, Any]]
        for rm in self.host.rooms:
            seg = rm.properties.ph.ph_bldg_segment
            if seg is None:
                continue
            seg_id = seg.identifier
            if seg_id in ph_bldg_segments:
                if ph_bldg_segments[seg_id] is seg:
                    continue
                if seg.to_dict() != ph_bldg_segment_dicts[seg_id]:
                    raise ValueError("Conflicting BldgSegment objects share identifier {!r}.".format(seg_id))
            else:
                ph_bldg_segments[seg_id] = seg
                ph_bldg_segment_dicts[seg_id] = seg.to_dict()

        return list(ph_bldg_segment_dicts.values())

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
        d["bldg_segments"] = self._get_bldg_segment_dicts()
        d["team"] = self.team.to_dict()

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
            * tuple[dict[str, BldgSegment], ProjectTeam]: ModelPhProperties Objects
        """
        assert "ph" in data["properties"], "HB-Model Dictionary possesses no ModelPhProperties?"

        bldg_segments_ = {}  # type: Dict[str, BldgSegment]
        bldg_segment_input_dicts_ = {}  # type: Dict[str, Dict[str, Any]]
        bldg_segment_dicts_ = {}  # type: Dict[str, Dict[str, Any]]
        for seg_dict in data["properties"]["ph"]["bldg_segments"]:
            seg_id = seg_dict.get("identifier", "")
            if seg_id in bldg_segments_:
                if seg_dict == bldg_segment_input_dicts_[seg_id]:
                    continue
                seg = BldgSegment.from_dict(seg_dict)
                if seg_id not in bldg_segment_dicts_:
                    bldg_segment_dicts_[seg_id] = bldg_segments_[seg_id].to_dict()
                if seg.to_dict() != bldg_segment_dicts_[seg_id]:
                    raise ValueError("Conflicting BldgSegment objects share identifier {!r}.".format(seg_id))
            else:
                bldg_segments_[seg_id] = BldgSegment.from_dict(seg_dict)
                bldg_segment_input_dicts_[seg_id] = seg_dict

        # -- 'team' was added in v1.14.0: older HBJSON lacks it
        team_dict = data["properties"]["ph"].get("team", None)
        team = ProjectTeam.from_dict(team_dict) if team_dict is not None else ProjectTeam()

        return bldg_segments_, team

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

        migrate_legacy_equipment_collections(self.host.rooms)

        # apply the .ph properties to all the sub-model objects in the HB-Model
        for room, room_dict in zip(self.host.rooms, room_ph_dicts):
            if not room_dict:
                continue
            room.properties.ph.apply_properties_from_dict(room_dict, bldg_segments)

        apertures = []
        faces = []
        for hb_room in self.host.rooms:
            for face in hb_room.faces:
                faces.append(face)
                for aperture in face.apertures:
                    apertures.append(aperture)

        for face, face_dict in zip(faces, face_ph_dicts):
            face.properties.ph.apply_properties_from_dict(face_dict)

        for aperture, ap_dict in zip(apertures, ap_ph_dicts):
            aperture.properties.ph.apply_properties_from_dict(ap_dict)

        # -- A Door in HBJSON from before Doors had .ph properties has no dict: it keeps the defaults.
        for door, dr_dict in zip(self.host.doors, dr_ph_dicts):
            if not dr_dict:
                continue
            door.properties.ph.apply_properties_from_dict(dr_dict)
