# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""PH 'Space' and Related Sub-object Classes (FloorSegments, etc)."""

from copy import copy, deepcopy
from math import isinf, isnan, radians, sqrt
from numbers import Real

try:
    pass
except:
    pass  # IronPython

try:
    from ladybug_geometry.geometry3d.face import Face3D as LBFace3D
    from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D
    from ladybug_geometry.geometry3d.polyface import Polyface3D
except ImportError as e:
    raise ImportError("\nFailed to import ladybug_geometry:\n\t{}".format(e))

try:
    from honeybee import room
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_ph import _base
    from honeybee_ph.properties.space import SpaceProperties
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))


class SpaceFloorSegment(_base._Base):
    """A single floor area polygon within a PH Space.

    Represents one contiguous floor region with its own geometry, weighting
    factor (for iCFA/TFA calculations), and net area factor. A Space contains
    one or more SpaceFloorSegments via SpaceFloor and SpaceVolume.

    Attributes:
        geometry (Optional[LBFace3D]): The planar 3D geometry of this segment.
            None if not yet assigned.
        weighting_factor (float): Multiplier for iCFA/TFA area calculation.
            Default: 1.0 (no reduction).
        net_area_factor (float): Multiplier for net usable area calculation.
            Default: 1.0 (full area counts).
        reference_point (Optional[Point3D]): Point used for spatial containment
            testing (is this segment inside an HB-Room?). Usually the face
            centroid, but adjusted for non-convex shapes (L, U).
    """

    def __init__(self):
        super(SpaceFloorSegment, self).__init__()
        self.geometry = None  # type: Optional[LBFace3D]
        self.weighting_factor = 1.0
        self.net_area_factor = 1.0

        # -- Reference Point Note: Usually this is just the center, although for
        # -- more complex shaped like 'L' and 'U' it cannot just be the center.
        # -- In those cases, it should be a point 'on' the surface, as near to the
        # -- center as possible. This point is used for testing hosting of the
        # -- SpaceFloorSegment 'inside' an HB-Room.
        self.reference_point = None  # type: Optional[Point3D]

    @property
    def weighted_floor_area(self):
        # type: () -> float
        """The floor area of the floor segment weighted by any reduction factors (iFCA, TFA)"""
        if self.geometry:
            return self.geometry.area * self.weighting_factor
        else:
            return 0

    @property
    def floor_area(self):
        # type: () -> float
        """The floor area of the floor segment UN-weighted by any reduction factors (iFCA, TFA)"""
        if self.geometry:
            return self.geometry.area
        else:
            return 0

    @property
    def net_floor_area(self):
        # type: () -> float
        """The net area of the floor segment"""
        return self.floor_area * self.net_area_factor

    @property
    def weighted_net_floor_area(self):
        # type: () -> float
        """The net area of the floor segment weighted by any reduction factors (iFCA, TFA)"""
        return self.floor_area * self.net_area_factor * self.weighting_factor

    def to_dict(self, include_mesh=False, *args, **kwargs):
        # type: (bool, list, dict) -> Dict[str, Any]
        d = {}

        d["identifier"] = self.identifier
        d["display_name"] = self.display_name
        d["user_data"] = copy(self.user_data)
        d["weighting_factor"] = self.weighting_factor
        d["net_area_factor"] = self.net_area_factor

        # -- serialize the properties as well, in case they are needed by the user
        # -- outside the 3D model (ie: in a web-API, etc..)
        d["floor_area"] = self.floor_area
        d["weighted_floor_area"] = self.weighted_floor_area
        d["net_floor_area"] = self.net_floor_area
        d["weighted_net_floor_area"] = self.weighted_net_floor_area

        if self.reference_point:
            d["reference_point"] = self.reference_point.to_dict()

        d["geometry"] = None
        if include_mesh and self.geometry:
            geom_dict = self.geometry.to_dict()  # type: dict[str, Any]
            geom_dict["mesh"] = self.geometry.triangulated_mesh3d.to_dict()
            d["geometry"] = geom_dict
        elif self.geometry:
            d["geometry"] = self.geometry.to_dict()

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> SpaceFloorSegment
        new_obj = cls()

        # -- 'identifier', 'display_name' and 'user_data' were added in v1.13.0: older HBJSON lacks them
        new_obj.set_base_attrs_from_dict(_input_dict)
        new_obj.weighting_factor = _input_dict.get("weighting_factor", 1.0)
        new_obj.net_area_factor = _input_dict.get("net_area_factor", 1.0)

        geom_dict = _input_dict.get("geometry", None)
        if geom_dict:
            new_obj.geometry = LBFace3D.from_dict(geom_dict)

        ref_pt_dict = _input_dict.get("reference_point", None)
        if ref_pt_dict:
            new_obj.reference_point = Point3D.from_dict(ref_pt_dict)

        return new_obj

    def __copy__(self):
        # type: () -> SpaceFloorSegment
        new_obj = SpaceFloorSegment()

        new_obj.set_base_attrs_from_source(self)

        # -- Ladybug geometry never changes after it is made, so copies share it, as Honeybee's Face does.
        new_obj.geometry = self.geometry

        if self.reference_point is not None:
            new_obj.reference_point = self.reference_point.duplicate()

        new_obj.weighting_factor = self.weighting_factor
        new_obj.net_area_factor = self.net_area_factor

        return new_obj

    def duplicate(self):
        # type: () -> SpaceFloorSegment
        return self.__copy__()

    def duplicate_geometry(self):
        # type: () -> LBFace3D
        try:
            return self.geometry.duplicate()  # type: ignore
        except AttributeError as e:
            msg = "\n\tSpaceFloorSegment {} has no geometry? " "Cannot duplicate it.".format(self)
            raise AttributeError(msg, e)

    def move(self, moving_vec3D):
        # type: (Vector3D) -> SpaceFloorSegment
        """Move the SpaceFloorSegment along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance to move.

        Returns:
        --------
            * SpaceFloorSegment: A new SpaceFloorSegment with the move applied.
        """
        dup_floor_seg = self.duplicate()
        if self.geometry:
            dup_floor_seg.geometry = self.geometry.move(moving_vec3D)
        if self.reference_point:
            dup_floor_seg.reference_point = self.reference_point.move(moving_vec3D)
        return dup_floor_seg

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> SpaceFloorSegment
        """Rotate the SpaceFloorSegment by a certain angle around an axis and origin.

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
            * SpaceFloorSegment: A new SpaceFloorSegment with the rotation applied.
        """
        dup_floor_seg = self.duplicate()
        if self.geometry:
            dup_floor_seg.geometry = self.geometry.rotate(axis_vec3D, radians(angle_degrees), origin_pt3D)
        if self.reference_point is not None:
            new_pt = Point3D.from_array(self.reference_point.rotate(axis_vec3D, radians(angle_degrees), origin_pt3D))
            dup_floor_seg.reference_point = new_pt
        return dup_floor_seg

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> SpaceFloorSegment
        """Rotate the SpaceFloorSegment counterclockwise in the XY plane.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * SpaceFloorSegment: A new SpaceFloorSegment with the rotation applied.
        """
        dup_floor_seg = self.duplicate()
        if self.geometry:
            dup_floor_seg.geometry = self.geometry.rotate_xy(radians(angle_degrees), origin_pt3D)
        if self.reference_point:
            new_pt = Point3D.from_array(self.reference_point.rotate_xy(radians(angle_degrees), origin_pt3D))
            dup_floor_seg.reference_point = new_pt
        return dup_floor_seg

    def reflect(self, normal_vec3D, origin_pt3D):
        # type: (Vector3D, Point3D) -> SpaceFloorSegment
        """Reflect the SpaceFloorSegment across a plane.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): The normal vector for the reflection plane.
                Must be normalized.
            * origin_pt3D (Point3D): The origin of the reflection plane.

        Returns:
        --------
            * SpaceFloorSegment: A new SpaceFloorSegment with the reflection applied.
        """
        dup_floor_seg = self.duplicate()
        if self.geometry:
            dup_floor_seg.geometry = self.geometry.reflect(normal_vec3D, origin_pt3D)
        if self.reference_point:
            new_pt = Point3D.from_array(self.reference_point.reflect(normal_vec3D, origin_pt3D))
            dup_floor_seg.reference_point = new_pt
        return dup_floor_seg

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> SpaceFloorSegment
        """Scale the SpaceFloorSegment by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): The scaling factor.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, scales from the World origin (0, 0, 0).

        Returns:
        --------
            * SpaceFloorSegment: A new SpaceFloorSegment with the scaling applied.
        """
        dup_floor_seg = self.duplicate()
        if self.geometry:
            dup_floor_seg.geometry = self.geometry.scale(scale_factor, origin_pt3D)
        if self.reference_point:
            new_pt = Point3D.from_array(self.reference_point.scale(scale_factor, origin_pt3D))
            dup_floor_seg.reference_point = new_pt
        return dup_floor_seg

    def __str__(self):
        return "{}(weighting_factor={!r}, geometry={!r}, reference_point={!r}, net_area_factor={!r})".format(
            self.__class__.__name__,
            self.weighting_factor,
            self.geometry,
            self.reference_point,
            self.net_area_factor,
        )

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class SpaceFloor(_base._Base):
    """A collection of SpaceFloorSegments representing one floor level.

    Contains one or more floor segments and optional merged geometry
    representing the full floor outline.

    Attributes:
        geometry (Optional[LBFace3D]): The merged 3D face for this floor level.
            None if not yet assigned.
    """

    def __init__(self):
        super(SpaceFloor, self).__init__()
        self._floor_segments = list()  # type: List[SpaceFloorSegment]
        self.geometry = None  # type: Optional[LBFace3D]

    @property
    def reference_points(self):
        # type() -> list[Point3D]
        """Returns a list of the Floor's FloorSegment reference points."""
        return [seg.reference_point for seg in self.floor_segments]

    @property
    def weighted_floor_area(self):
        # type: () ->  float
        """The total floor area of all floor segments, weighted by any reduction factors (iFCA, TFA)"""
        return sum((seg.weighted_floor_area for seg in self.floor_segments))

    @property
    def floor_area(self):
        # type: () ->  float
        """The total floor area of all floor segments, UN-weighted by any reduction factors (iFCA, TFA)"""
        return sum((seg.floor_area for seg in self.floor_segments))

    @property
    def net_floor_area(self):
        # type: () ->  float
        """The total net floor area of all floor segments"""
        return sum((seg.net_floor_area for seg in self.floor_segments))

    @property
    def weighted_net_floor_area(self):
        # type: () ->  float
        """The total net floor area of all floor segments, weighted by any reduction factors (iFCA, TFA)"""
        return sum((seg.weighted_net_floor_area for seg in self.floor_segments))

    def add_floor_segment(self, _floor_seg):
        # type: (SpaceFloorSegment) -> None
        """Add a new SpaceFloorSegment to the SpaceFloor.

        Arguments:
        ----------
            * _floor_seg (SpaceFloorSegment): The SpaceFloorSegment to add to the SpaceFloor.

        Returns:
        --------
            * None
        """
        if not _floor_seg:
            return
        self._floor_segments.append(_floor_seg)

    def clear_floor_segments(self):
        self._floor_segments = list()

    @property
    def floor_segments(self):
        # type: () -> list[SpaceFloorSegment]
        return self._floor_segments

    def __copy__(self, _include_floor_segments=True):
        # type: (bool) -> SpaceFloor
        new_floor = SpaceFloor()

        new_floor.set_base_attrs_from_source(self)
        new_floor.geometry = self.geometry  # -- Shared: Ladybug geometry never changes after it is made

        if _include_floor_segments:
            for seg in self.floor_segments:
                new_floor.add_floor_segment(seg.duplicate())

        return new_floor

    def duplicate(self, _include_floor_segments=True):
        # type: (bool) -> SpaceFloor
        return self.__copy__(_include_floor_segments)

    def duplicate_geometry(self):
        # type: () -> LBFace3D
        if self.geometry is not None:
            return copy(self.geometry)
        else:
            msg = "\n\tSpaceFloorSegment {} has to .geometry? Cannot duplicate.".format(self)
            raise AttributeError(msg)

    def to_dict(self, include_mesh=False, *args, **kwargs):
        # type: (bool, list, dict) -> Dict[str, Any]
        d = {}

        d["identifier"] = self.identifier
        d["display_name"] = self.display_name
        d["user_data"] = copy(self.user_data)
        d["floor_segments"] = [seg.to_dict(include_mesh) for seg in self.floor_segments]

        d["geometry"] = None
        if include_mesh and self.geometry:
            geom_dict = self.geometry.to_dict()  # type: dict[str, Any]
            geom_dict["mesh"] = self.geometry.triangulated_mesh3d.to_dict()
            d["geometry"] = geom_dict
        elif self.geometry:
            d["geometry"] = self.geometry.to_dict()

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> SpaceFloor
        new_obj = cls()

        # -- 'identifier', 'display_name' and 'user_data' were added in v1.13.0: older HBJSON lacks them
        new_obj.set_base_attrs_from_dict(_input_dict)

        geom_dict = _input_dict.get("geometry", None)
        if geom_dict:
            new_obj.geometry = LBFace3D.from_dict(geom_dict)

        flr_seg_dicts = _input_dict.get("floor_segments", [])
        for seg_dict in flr_seg_dicts:
            new_obj.add_floor_segment(SpaceFloorSegment.from_dict(seg_dict))

        return new_obj

    def move(self, moving_vec3D):
        # type: (Vector3D) -> SpaceFloor
        """Move the SpaceFloor along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance to move.

        Returns:
        --------
            * SpaceFloor: A new SpaceFloor with the move applied.
        """
        dup_floor = self.duplicate(_include_floor_segments=False)
        if self.geometry:
            dup_floor.geometry = self.geometry.move(moving_vec3D)
        for seg in self.floor_segments:
            dup_floor.add_floor_segment(seg.move(moving_vec3D))
        return dup_floor

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> SpaceFloor
        """Rotate the SpaceFloor by a certain angle around an axis and origin.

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
            * SpaceFloor: A new SpaceFloor with the rotation applied.
        """
        dup_floor = self.duplicate(_include_floor_segments=False)
        if self.geometry:
            dup_floor.geometry = self.geometry.rotate(axis_vec3D, radians(angle_degrees), origin_pt3D)
        for seg in self.floor_segments:
            dup_floor.add_floor_segment(seg.rotate(axis_vec3D, angle_degrees, origin_pt3D))
        return dup_floor

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> SpaceFloor
        """Rotate the SpaceFloor counterclockwise in the XY plane.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * SpaceFloor: A new SpaceFloor with the rotation applied.
        """
        dup_floor = self.duplicate(_include_floor_segments=False)
        if self.geometry:
            dup_floor.geometry = self.geometry.rotate_xy(radians(angle_degrees), origin_pt3D)
        for seg in self.floor_segments:
            dup_floor.add_floor_segment(seg.rotate_xy(angle_degrees, origin_pt3D))
        return dup_floor

    def reflect(self, normal_vec3D, origin_pt3D):
        # type: (Vector3D, Point3D) -> SpaceFloor
        """Reflect the SpaceFloor across a plane.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): The normal vector for the reflection plane.
                Must be normalized.
            * origin_pt3D (Point3D): The origin of the reflection plane.

        Returns:
        --------
            * SpaceFloor: A new SpaceFloor with the reflection applied.
        """
        dup_floor = self.duplicate(_include_floor_segments=False)
        if self.geometry:
            dup_floor.geometry = self.geometry.reflect(normal_vec3D, origin_pt3D)
        for seg in self.floor_segments:
            dup_floor.add_floor_segment(seg.reflect(normal_vec3D, origin_pt3D))
        return dup_floor

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> SpaceFloor
        """Scale the SpaceFloor by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): The scaling factor.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, scales from the World origin (0, 0, 0).

        Returns:
        --------
            * SpaceFloor: A new SpaceFloor with the scaling applied.
        """
        dup_floor = self.duplicate(_include_floor_segments=False)
        if self.geometry:
            dup_floor.geometry = self.geometry.scale(scale_factor, origin_pt3D)
        for seg in self.floor_segments:
            dup_floor.add_floor_segment(seg.scale(scale_factor, origin_pt3D))
        return dup_floor

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


def _floats(_values):
    # type: (Any) -> Tuple[float, float, float]
    """Return exactly three numbers as floats, or raise a TypeError or ValueError."""
    x, y, z = _values
    return (float(x), float(y), float(z))


def _unit_vector(_values):
    # type: (Any) -> Tuple[float, float, float]
    """Normalize a vector with the same steps as Ladybug, so that the last digit also matches."""
    x, y, z = _floats(_values)
    length = sqrt(x**2 + y**2 + z**2)
    return (x / length, y / length, z / length)


class _UnreadFace(object):
    """One face of a loaded SpaceVolume, held as plain numbers until something reads it.

    A volume and all of its copies share these, so each face is built at most once.
    That is safe because nothing outside can reach the numbers: the input is copied,
    and to_dict() returns new lists and dicts every time.
    """

    def __init__(self, _face_dict):
        # type: (Dict[str, Any]) -> None
        self._numbers = self._hold(_face_dict)  # type: Any
        self._source = deepcopy(_face_dict) if self._numbers is None else None
        self._face = None  # type: Optional[LBFace3D]

    @staticmethod
    def _hold(_face_dict):
        # type: (Dict[str, Any]) -> Any
        """Return (boundary, (n, o, x), holes) as tuples, or None if anything is missing or of another kind."""
        try:
            plane, holes = _face_dict["plane"], _face_dict.get("holes")
            return (
                tuple([(pt[0], pt[1], pt[2]) for pt in _face_dict["boundary"]]),
                tuple([(v[0], v[1], v[2]) for v in (plane["n"], plane["o"], plane["x"])]),
                () if holes is None else tuple([tuple([(pt[0], pt[1], pt[2]) for pt in hole]) for hole in holes]),
            )
        except (AttributeError, IndexError, KeyError, TypeError):
            return None

    def face(self):
        # type: () -> LBFace3D
        """Return the face, building it on the first call."""
        if self._face is None:
            source = self._source
            if self._numbers is not None:
                boundary, (n, o, x), holes = self._numbers
                source = {"boundary": boundary, "plane": {"n": n, "o": o, "x": x}, "holes": holes}
            self._face = LBFace3D.from_dict(source)
        return self._face

    def to_dict(self):
        # type: () -> Dict[str, Any]
        """Return the face's dict, building the face only if Ladybug would change or might reject the numbers."""
        if self._face is None and self._numbers is not None:
            try:
                return self._numbers_to_dict(*self._numbers)
            except (AttributeError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                pass
        return self.face().to_dict()

    @staticmethod
    def _numbers_to_dict(_boundary, _plane, _holes):
        # type: (Any, Any, Any) -> Dict[str, Any]
        """Return what Face3D.to_dict() would write. Raises an error if the face has to be built first."""
        n, o, x = _unit_vector(_plane[0]), _floats(_plane[1]), _unit_vector(_plane[2])
        boundary = [_floats(pt) for pt in _boundary]
        holes = [[_floats(pt) for pt in hole] for hole in _holes]

        if min([len(loop) for loop in [boundary] + holes]) < 3:
            raise ValueError("Ladybug rejects a boundary or hole with fewer than 3 vertices.")
        if not abs(n[0] * x[0] + n[1] * x[1] + n[2] * x[2]) < 1e-2:
            raise ValueError("Ladybug rejects a plane whose X-axis and normal are not orthogonal.")
        if holes and len(boundary) + sum([len(hole) for hole in holes]) > LBFace3D.HOLE_VERTEX_THRESHOLD:
            raise ValueError("Ladybug can fail to merge the holes of a face with this many vertices.")

        # -- Ladybug reverses a clockwise boundary. Use its own steps, so that rounding gives the same answer.
        y = (n[1] * x[2] - n[2] * x[1], -n[0] * x[2] + n[2] * x[0], n[0] * x[1] - n[1] * x[0])
        offsets = [(pt[0] - o[0], pt[1] - o[1], pt[2] - o[2]) for pt in boundary]
        flat = [(x[0] * a + x[1] * b + x[2] * c, y[0] * a + y[1] * b + y[2] * c) for a, b, c in offsets]
        double_area = 0
        for i, pt in enumerate(flat):
            double_area += flat[i - 1][0] * pt[1] - flat[i - 1][1] * pt[0]
        if double_area < 0:
            raise ValueError("Ladybug reverses a clockwise boundary.")

        face_dict = {"type": "Face3D", "boundary": boundary, "plane": {"type": "Plane", "n": n, "o": o, "x": x}}
        if holes:
            face_dict["holes"] = holes
        return face_dict


class SpaceVolume(_base._Base):
    """A 3D volume within a PH Space, defined by a floor and ceiling height.

    Contains a SpaceFloor (with floor segments) and enclosing geometry faces.
    A Space contains one or more SpaceVolumes to represent rooms with varying
    ceiling heights.

    Attributes:
        avg_ceiling_height (float): Average clear ceiling height in the same
            coordinate units as the Space geometry. Default: 2.5.
        floor (SpaceFloor): The floor level for this volume.
        geometry (List[LBFace3D]): The enclosing 3D face geometry. A volume loaded
            with from_dict() builds its faces the first time this is read, and
            raises a ValueError then if they are not valid.
    """

    def __init__(self):
        super(SpaceVolume, self).__init__()
        self.avg_ceiling_height = 2.5
        self.floor = SpaceFloor()
        self._geometry = []  # type: List[LBFace3D]
        self._unread_faces = ()  # type: Tuple[_UnreadFace, ...]

    def __setstate__(self, state):
        # type: (Dict[str, Any]) -> None
        self.__dict__.update(state)
        if "geometry" in state:  # -- A pickle made before 'geometry' was a property
            self.geometry = self.__dict__.pop("geometry")

    @property
    def geometry(self):
        # type: () -> List[LBFace3D]
        """The enclosing 3D face geometry, as an editable list. Loaded faces are built on the first read."""
        if self._unread_faces:
            self.geometry = self._from_unread_faces(_UnreadFace.face)
        return self._geometry

    @geometry.setter
    def geometry(self, _faces):
        # type: (List[LBFace3D]) -> None
        self._geometry = _faces
        self._unread_faces = ()

    def _from_unread_faces(self, _method):
        # type: (Callable[[_UnreadFace], Any]) -> List[Any]
        """Call one _UnreadFace method on every unread face. An error names this volume and the face."""
        results = []
        for i, unread_face in enumerate(self._unread_faces):
            try:
                results.append(_method(unread_face))
            except Exception as e:
                raise ValueError(
                    "The geometry of SpaceVolume '{}' (identifier: {}) is not valid. "
                    "Could not build face {} of {}: {}: {}".format(
                        self.display_name, self.identifier, i + 1, len(self._unread_faces), e.__class__.__name__, e
                    )
                )
        return results

    @property
    def net_volume(self):
        # type: () -> float
        """The Interior Net Volume (Vn50)."""
        return self.net_floor_area * self.avg_ceiling_height

    @property
    def weighted_floor_area(self):
        # type: () -> float
        """The total floor area of all floor segments in the Volume, weighted by any reduction factors (iFCA, TFA)"""
        return self.floor.weighted_floor_area

    @property
    def floor_area(self):
        # type: () -> float
        """The total floor area of all floor segments in the Volume, UN-weighted by any reduction factors (iFCA, TFA)"""
        return self.floor.floor_area

    @property
    def net_floor_area(self):
        # type: () -> float
        """The total net floor area of all floor segments in the Volume"""
        return self.floor.net_floor_area

    @property
    def weighted_net_floor_area(self):
        # type: () -> float
        """The total net floor area of all floor segments in the Volume, weighted by any reduction factors (iFCA, TFA)"""
        return self.floor.weighted_net_floor_area

    @property
    def reference_points(self):
        # type() -> list[Point3D]
        """Returns the Volume's FloorSegment reference points (center)."""
        return self.floor.reference_points

    @property
    def floor_segment_surfaces(self):
        # type: () -> List[Optional[LBFace3D]]
        return [flr_seg.geometry for flr_seg in self.floor.floor_segments]

    @property
    def floor_segments(self):
        # type: () -> List[SpaceFloorSegment]
        return self.floor.floor_segments

    def clear_volume_geometry(self):
        # type: () -> None
        """Delete all the geometry from the SpaceVolume."""
        self.geometry = []

    def __copy__(self, _include_floor=True):
        # type: (bool) -> SpaceVolume
        new_volume = SpaceVolume()

        new_volume.set_base_attrs_from_source(self)
        new_volume.avg_ceiling_height = self.avg_ceiling_height

        if _include_floor:
            new_volume.floor = self.floor.duplicate()

        # -- Each copy has its own list of the same faces: Ladybug geometry never changes after it is made.
        # -- Faces that nothing has read yet stay unread in the copy.
        new_volume._geometry = list(self._geometry)
        new_volume._unread_faces = self._unread_faces

        return new_volume

    def duplicate(self, _include_floor=True):
        # type: (bool) -> SpaceVolume
        return self.__copy__(_include_floor)

    def to_dict(self, include_mesh=False, *args, **kwargs):
        # type: (bool, list, dict) -> Dict[str, Any]
        d = {}  # type: dict[str, Any]

        d["identifier"] = self.identifier
        d["display_name"] = self.display_name
        d["user_data"] = copy(self.user_data)

        d["avg_ceiling_height"] = self.avg_ceiling_height
        d["floor"] = self.floor.to_dict(include_mesh)

        if self._unread_faces and not include_mesh:
            d["geometry"] = self._from_unread_faces(_UnreadFace.to_dict)
            return d

        d["geometry"] = []
        for geom in self.geometry:
            g_dict = geom.to_dict()  # type: dict[str, Any]
            if include_mesh:
                g_dict["mesh"] = geom.triangulated_mesh3d.to_dict()
            d["geometry"].append(g_dict)

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> SpaceVolume
        new_obj = cls()

        # -- 'identifier', 'display_name' and 'user_data' were added in v1.13.0: older HBJSON lacks them
        new_obj.set_base_attrs_from_dict(_input_dict)

        new_obj.avg_ceiling_height = _input_dict.get("avg_ceiling_height")
        new_obj.floor = SpaceFloor.from_dict(_input_dict.get("floor", {}))

        new_obj._unread_faces = tuple([_UnreadFace(d) for d in _input_dict.get("geometry", [])])

        return new_obj

    def move(self, moving_vec3D):
        # type: (Vector3D) -> SpaceVolume
        """Move the SpaceVolume along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance to move.

        Returns:
        --------
            * SpaceVolume: A new SpaceVolume with the move applied.
        """
        dup_volume = self.duplicate(_include_floor=False)
        dup_volume.geometry = [f.move(moving_vec3D) for f in self.geometry]
        dup_volume.floor = self.floor.move(moving_vec3D)
        return dup_volume

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> SpaceVolume
        """Rotate the SpaceVolume by a certain angle around an axis and origin.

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
            * SpaceVolume: A new SpaceVolume with the rotation applied.
        """
        dup_volume = self.duplicate(_include_floor=False)
        dup_volume.geometry = [f.rotate(axis_vec3D, radians(angle_degrees), origin_pt3D) for f in self.geometry]
        dup_volume.floor = self.floor.rotate(axis_vec3D, angle_degrees, origin_pt3D)
        return dup_volume

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> SpaceVolume
        """Rotate the SpaceVolume counterclockwise in the XY plane.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * SpaceVolume: A new SpaceVolume with the rotation applied.
        """
        dup_volume = self.duplicate(_include_floor=False)
        dup_volume.geometry = [f.rotate_xy(radians(angle_degrees), origin_pt3D) for f in self.geometry]
        dup_volume.floor = self.floor.rotate_xy(angle_degrees, origin_pt3D)
        return dup_volume

    def reflect(self, normal_vec3D, origin_pt3D):
        # type: (Vector3D, Point3D) -> SpaceVolume
        """Reflect the SpaceVolume across a plane.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): The normal vector for the reflection plane.
                Must be normalized.
            * origin_pt3D (Point3D): The origin of the reflection plane.

        Returns:
        --------
            * SpaceVolume: A new SpaceVolume with the reflection applied.
        """
        dup_volume = self.duplicate(_include_floor=False)
        dup_volume.geometry = [f.reflect(normal_vec3D, origin_pt3D) for f in self.geometry]
        dup_volume.floor = self.floor.reflect(normal_vec3D, origin_pt3D)
        return dup_volume

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> SpaceVolume
        """Scale the SpaceVolume by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): The scaling factor.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, scales from the World origin (0, 0, 0).

        Returns:
        --------
            * SpaceVolume: A new SpaceVolume with the scaling applied.
        """
        dup_volume = self.duplicate(_include_floor=False)
        dup_volume.geometry = [f.scale(scale_factor, origin_pt3D) for f in self.geometry]
        dup_volume.avg_ceiling_height = self.avg_ceiling_height * scale_factor
        dup_volume.floor = self.floor.scale(scale_factor, origin_pt3D)
        return dup_volume

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class Space(_base._Base):
    """A Passive House Space representing an occupiable floor area.

    A Space is the PH equivalent of a room-level unit for area and volume
    accounting. It contains one or more SpaceVolumes, each with their own
    floor segments and ceiling heights. Spaces are hosted inside HB-Rooms.

    Attributes:
        quantity (int): Number of identical spaces (for repetition). Default: 1.
        wufi_type (int): WUFI-Passive space type code. Default: 99 (User-Defined).
        name (str): User-facing space name.
        number (str): Space number or identifier string.
        host (Optional[room.Room]): The parent Honeybee Room hosting this space.
    """

    def __init__(self, _host=None):
        # type: (Optional[room.Room]) -> None
        super(Space, self).__init__()
        self.quantity = 1
        self.wufi_type = 99  # -- User-Defined
        self.name = ""
        self.number = ""
        self.host = _host

        self._volumes = list()
        self.properties = SpaceProperties(self)

    @classmethod
    def from_room(cls, hb_room, avg_ceiling_height):
        # type: (room.Room, float) -> Space
        """Build a default Passive House Space from a Honeybee Room.

        Each horizontal Honeybee Floor face becomes one floor segment, one
        floor, and one volume. Floor-face winding is normalized only for the
        upward World-Z extrusion; the source geometry remains attached to the
        generated floor and segment. The returned Space is not attached to the
        Room, so callers retain control of Room mutation and final iCFA/TFA
        reductions.

        Arguments:
        ----------
            * hb_room (room.Room): The Honeybee Room whose Floor faces define
                the generated Space.
            * avg_ceiling_height (float): Required positive, finite extrusion
                height in the same coordinate units as the Room geometry.

        Returns:
        --------
            * Space: A default Space hosted by, but not attached to, hb_room.
        """
        if not isinstance(hb_room, room.Room):
            raise TypeError("hb_room must be a Honeybee Room. Got {}.".format(type(hb_room)))

        if (
            isinstance(avg_ceiling_height, bool)
            or not isinstance(avg_ceiling_height, Real)
            or isnan(avg_ceiling_height)
            or isinf(avg_ceiling_height)
            or avg_ceiling_height <= 0
        ):
            raise ValueError("avg_ceiling_height must be a finite number greater than zero.")
        ceiling_height = float(avg_ceiling_height)

        floor_faces = hb_room.floors
        if not floor_faces:
            raise ValueError("Honeybee Room '{}' has no Floor faces.".format(hb_room.display_name))

        floor_geometry_and_polyfaces = []
        for floor_face in floor_faces:
            floor_geometry = floor_face.geometry
            try:
                is_horizontal = floor_geometry.is_horizontal(1e-7)
            except (AttributeError, TypeError, ValueError):
                is_horizontal = False
            if not is_horizontal:
                raise ValueError(
                    "Honeybee Room '{}' Floor face '{}' must be horizontal for World-Z extrusion.".format(
                        hb_room.display_name, floor_face.identifier
                    )
                )

            extrusion_geometry = floor_geometry if floor_geometry.normal.z > 0 else floor_geometry.flip()
            try:
                volume_polyface = Polyface3D.from_offset_face(extrusion_geometry, ceiling_height)
            except Exception as e:
                raise ValueError(
                    "Honeybee Room '{}' Floor face '{}' could not be extruded: {}".format(
                        hb_room.display_name, floor_face.identifier, e
                    )
                )
            if not volume_polyface.is_solid:
                raise ValueError(
                    "Honeybee Room '{}' Floor face '{}' could not be extruded into a solid volume.".format(
                        hb_room.display_name, floor_face.identifier
                    )
                )
            floor_geometry_and_polyfaces.append((floor_geometry, volume_polyface))

        new_volumes = []
        for floor_geometry, volume_polyface in floor_geometry_and_polyfaces:
            new_segment = SpaceFloorSegment()
            new_segment.geometry = floor_geometry
            new_segment.reference_point = floor_geometry.center
            new_segment.weighting_factor = 1.0
            new_segment.net_area_factor = 1.0

            new_floor = SpaceFloor()
            new_floor.add_floor_segment(new_segment)
            new_floor.geometry = floor_geometry

            new_volume = SpaceVolume()
            new_volume.floor = new_floor
            new_volume.avg_ceiling_height = ceiling_height
            new_volume.geometry = list(volume_polyface.faces)
            new_volumes.append(new_volume)

        new_space = cls(_host=hb_room)
        new_space.name = "{}_default_space".format(hb_room.display_name)
        new_space.add_new_volumes(new_volumes)
        return new_space

    @property
    def display_name(self):
        # type: () -> str
        return "{}: {}-{}".format(self.__class__.__name__, self.number, self.name)

    @property
    def full_name(self):
        # type: () -> str
        return "{}-{}".format(self.number, self.name)

    @property
    def net_volume(self):
        # type: () -> float
        """The total interior net volume of all Volumes in the Space."""
        return sum([vol.net_volume for vol in self.volumes])

    @property
    def avg_clear_height(self):
        # type: () -> float
        """Returns the average floor-area-weighted height of all the Volumes in the Space"""

        total_weighted_height = 0
        for vol in self.volumes:
            total_weighted_height += vol.floor_area * vol.avg_ceiling_height

        return total_weighted_height / self.floor_area

    @property
    def weighted_floor_area(self):
        # type: () -> float
        """The total floor area of all floor segments in the Space, weighted by any reduction factors (iFCA, TFA)"""
        return sum((vol.weighted_floor_area for vol in self.volumes))

    @property
    def floor_area(self):
        # type: () -> float
        """The total floor area of all floor segments in the Space, UN-weighted by any reduction factors (iFCA, TFA)"""
        return sum((vol.floor_area for vol in self.volumes))

    @property
    def net_floor_area(self):
        # type: () -> float
        """The total net floor area of all floor segments in the Space"""
        return sum((vol.net_floor_area for vol in self.volumes))

    @property
    def weighted_net_floor_area(self):
        # type: () -> float
        """The total net floor area of all floor segments in the Space, weighted by any reduction factors (iFCA, TFA)"""
        return sum((vol.weighted_net_floor_area for vol in self.volumes))

    @property
    def average_floor_weighting_factor(self):
        # type: () -> float
        """Returns the average weighting factor (TFA/iCFA) for the Space's floor-segments."""
        return self.weighted_floor_area / self.floor_area

    @property
    def average_floor_net_area_factor(self):
        # type: () -> float
        """Returns the average net area factor for the Space's floor-segments."""
        return self.net_floor_area / self.floor_area

    @property
    def reference_points(self):
        # type: () -> list[Point3D]
        """Returns a list of the Space's Volume reference Points (center of the floor segments)."""
        pts = []
        for vol in self.volumes:
            pts += vol.reference_points
        return pts

    @property
    def volumes(self):
        # type: () -> List[SpaceVolume]
        return self._volumes

    @property
    def floor_segment_surfaces(self):
        # type: () -> List[List[Optional[LBFace3D]]]
        return [v.floor_segment_surfaces for v in self.volumes]

    @property
    def floor_segments(self):
        # type: () -> List[SpaceFloorSegment]
        return [f for v in self.volumes for f in v.floor_segments]

    def add_new_volumes(self, _new_volumes):
        # type: (Union[SpaceVolume, list[SpaceVolume]]) -> None
        """Add a new SpaceVolume or list of SpaceVolumes to the Space.

        Arguments:
        ----------
            * _new_volumes (list[SpaceVolume]): A list of the SpaceVolumes to add.

        Returns:
        --------
            *  None
        """
        if not isinstance(_new_volumes, (set, tuple, list)):
            _new_volumes = [_new_volumes]

        for new_vol in _new_volumes:
            self._volumes.append(new_vol)

    def clear_volumes(self):
        # type: () -> None
        """Delete all the Volumes from the Space."""
        self._volumes = []

    def __copy__(self, _host=None, _include_volumes=True):
        # type: (Any, bool) -> Space
        new_space = Space()

        new_space.set_base_attrs_from_source(self)

        if _host:
            new_space.host = _host
        else:
            new_space.host = self.host

        new_space.quantity = self.quantity
        new_space.wufi_type = self.wufi_type
        new_space.name = self.name
        new_space.number = self.number
        new_space.properties._duplicate_extension_attr(self.properties)
        if _include_volumes:
            new_space.add_new_volumes([vol.duplicate() for vol in self.volumes])

        return new_space

    def duplicate(self, _host=None, _include_volumes=True):
        # type: (Any, bool) -> Space
        return self.__copy__(_host, _include_volumes)

    def to_dict(self, include_mesh=False, *args, **kwargs):
        # type: (bool, list, dict) -> Dict[str, Any]
        d = {}

        d["identifier"] = self.identifier
        d["user_data"] = copy(self.user_data)

        d["quantity"] = self.quantity
        d["wufi_type"] = self.wufi_type
        d["name"] = self.name
        d["number"] = self.number
        d["volumes"] = [vol.to_dict(include_mesh) for vol in self.volumes]
        d["properties"] = self.properties.to_dict()

        return d

    @classmethod
    def from_dict(cls, _input_dict, _host):
        # type: (Dict[str, Any], Any) -> Space
        new_obj = cls(_host)

        # -- 'identifier' and 'user_data' were added in v1.13.0: older HBJSON lacks them
        new_obj.set_base_attrs_from_dict(_input_dict, display_name_key=None)

        new_obj.quantity = _input_dict["quantity"]
        new_obj.wufi_type = _input_dict["wufi_type"]
        new_obj.name = _input_dict["name"]
        new_obj.number = _input_dict["number"]
        new_obj.add_new_volumes([SpaceVolume.from_dict(d) for d in _input_dict["volumes"]])
        new_obj.properties = SpaceProperties.from_dict(_input_dict["properties"], _host=new_obj)
        new_obj.properties._load_extension_attr_from_dict(_input_dict["properties"])
        return new_obj

    def move(self, moving_vec3D):
        # type: (Vector3D) -> Space
        """Move the Space and its Volumes along a vector.

        Arguments:
        ----------
            * moving_vec3D (Vector3D): The direction and distance to move.

        Returns:
        --------
            * Space: A new Space with the move applied.
        """
        dup_space = self.duplicate(self.host, _include_volumes=False)
        dup_space.add_new_volumes([vol.move(moving_vec3D) for vol in self.volumes])
        dup_space.properties.move(moving_vec3D)
        return dup_space

    def rotate(self, axis_vec3D, angle_degrees, origin_pt3D):
        # type: (Vector3D, float, Point3D) -> Space
        """Rotate the Space and its Volumes around an axis and origin.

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
            * Space: A new Space with the rotation applied.
        """
        dup_space = self.duplicate(self.host, _include_volumes=False)
        dup_space.add_new_volumes([vol.rotate(axis_vec3D, angle_degrees, origin_pt3D) for vol in self.volumes])
        dup_space.properties.rotate(axis_vec3D, angle_degrees, origin_pt3D)
        return dup_space

    def rotate_xy(self, angle_degrees, origin_pt3D):
        # type: (float, Point3D) -> Space
        """Rotate the Space and its Volumes counterclockwise in the XY plane.

        Arguments:
        ----------
            * angle_degrees (float): The rotation angle in degrees.
            * origin_pt3D (Point3D): The origin around which to rotate.

        Returns:
        --------
            * Space: A new Space with the rotation applied.
        """
        dup_space = self.duplicate(self.host, _include_volumes=False)
        dup_space.add_new_volumes([vol.rotate_xy(angle_degrees, origin_pt3D) for vol in self.volumes])
        dup_space.properties.rotate_xy(angle_degrees, origin_pt3D)
        return dup_space

    def reflect(self, normal_vec3D, origin_pt3D):
        # type: (Vector3D, Point3D) -> Space
        """Reflect the Space and its Volumes across a plane.

        Arguments:
        ----------
            * normal_vec3D (Vector3D): The normal vector for the reflection plane.
                Must be normalized.
            * origin_pt3D (Point3D): The origin of the reflection plane.

        Returns:
        --------
            * Space: A new Space with the reflection applied.
        """
        dup_space = self.duplicate(self.host, _include_volumes=False)
        dup_space.add_new_volumes([vol.reflect(normal_vec3D, origin_pt3D) for vol in self.volumes])
        dup_space.properties.reflect(normal_vec3D)
        return dup_space

    def scale(self, scale_factor, origin_pt3D=None):
        # type: (float, Optional[Point3D]) -> Space
        """Scale the Space and its Volumes by a factor from an origin point.

        Arguments:
        ----------
            * scale_factor (float): The scaling factor.
            * origin_pt3D (Optional[Point3D]): The origin from which to scale.
                If None, scales from the World origin (0, 0, 0).

        Returns:
        --------
            * Space: A new Space with the scaling applied.
        """
        dup_space = self.duplicate(self.host, _include_volumes=False)
        dup_space.add_new_volumes([volume.scale(scale_factor, origin_pt3D) for volume in self.volumes])
        dup_space.properties.scale(scale_factor, origin_pt3D)
        return dup_space

    def __str__(self):
        return "{}(name={!r}, number={!r}, volumes={!r})".format(
            self.__class__.__name__, self.name, self.number, self.volumes
        )

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)
