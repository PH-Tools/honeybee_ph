# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Tools for working with Honeybee.face.Face objects."""

import bisect
import logging
import math
from collections import defaultdict

try:
    from typing import Dict, List, Sequence, Set, Tuple, TypeVar, Union
except ImportError:
    pass  # IronPython 2.7

try:
    T = TypeVar("T", bound="Union[face.Face, shade.Shade]")
except Exception:
    pass  # IronPython 2.7

try:
    from honeybee import face, shade
except ImportError:
    raise ImportError("Failed to import honeybee")

try:
    from ladybug_geometry.geometry3d import pointvector
    from ladybug_geometry.geometry3d.plane import Plane
except ImportError:
    raise ImportError("Failed to import ladybug_geometry")

logger = logging.getLogger(__name__)

# -- Added to each search distance below, so that no match is missed. Larger than the rounding error of any
# -- coordinate a building model would have (it was checked up to 1e9 model units from the origin).
_ROUNDING_MARGIN = 1e-6


def _hb_face_type_unique_key(_hb_face):
    # type: (face.Face | shade.Shade) -> str
    """Return a unique key for an HB-Face's type considering the type, construction, and bc."""
    return "{}_{}_{}".format(
        getattr(_hb_face, "type", "shade"),
        getattr(_hb_face, "boundary_condition", "shade"),
        _hb_face.properties.energy.construction.display_name,  # type: ignore
    )


def sort_hb_faces_by_type(_faces):
    # type: (Sequence[T]) -> List[List[T]]
    """Group HB-Faces by their type."""
    logger.debug("sort_hb_faces_by_type(_faces=[{}])".format(len(_faces)))

    d = defaultdict(list)
    for face in _faces:
        key = _hb_face_type_unique_key(face)
        d[key].append(face.duplicate())

    logger.debug("Returning: [{}] Groups".format(len(d.values())))
    return list(d.values())


def _cell_range(_min, _max, _cell_size):
    # type: (float, float, float) -> range
    """Return the grid-cell numbers which cover the distance from _min to _max."""
    return range(int(math.floor(_min / _cell_size)), int(math.floor(_max / _cell_size)) + 1)


class _PlaneIndex(object):
    """Finds the few Planes which might be co-planar with another, without testing them all.

    Planes are stored in cells by the direction of their normal and, in each cell, are sorted by their
    offset along the cell's first normal. The search may return Planes which are not co-planar, but
    never leaves out one which is: Plane.is_coplanar_tolerance() always makes the decision.
    """

    def __init__(self, _tolerance, _angle_tolerance):
        # type: (float, float) -> None
        self.tolerance = _tolerance
        # -- Two unit-vectors are never further apart than the angle between them
        self.reach = max(_angle_tolerance, 0.0) + _ROUNDING_MARGIN
        self.cell_size = self.reach * 2.0
        self.planes = []  # type: List[Plane]
        self.cells = {}  # type: Dict[Tuple[int, int, int], _PlaneIndexCell]

    def add(self, _plane):
        # type: (Plane) -> None
        """Add a Plane to the index. Planes are numbered in the order they are added."""
        n = _plane.n
        key = tuple(int(math.floor(v / self.cell_size)) for v in (n.x, n.y, n.z))
        if key not in self.cells:
            self.cells[key] = _PlaneIndexCell(_plane)
        self.cells[key].add(_plane, len(self.planes))
        self.planes.append(_plane)

    def possible_matches(self, _plane):
        # type: (Plane) -> List[int]
        """Return the numbers of the Planes which might be co-planar with the one given, in order."""
        matches = set()  # type: Set[int]
        for n in (_plane.n, _plane.n.reverse()):
            x_cells, y_cells, z_cells = [
                _cell_range(v - self.reach, v + self.reach, self.cell_size) for v in (n.x, n.y, n.z)
            ]
            for x in x_cells:
                for y in y_cells:
                    for z in z_cells:
                        cell = self.cells.get((x, y, z))
                        if cell is not None:
                            matches.update(cell.possible_matches(n, _plane.o, self.tolerance))
        return sorted(matches)


class _PlaneIndexCell(object):
    """The Planes of a _PlaneIndex whose normals point in nearly the same direction."""

    def __init__(self, _plane):
        # type: (Plane) -> None
        self.n = _plane.n
        self.o = _plane.o
        self.radius = 0.0  # -- Distance from self.o to the furthest Plane origin
        self.offsets = []  # type: List[Tuple[float, int, pointvector.Point3D]]

    def add(self, _plane, _number):
        # type: (Plane, int) -> None
        self.radius = max(self.radius, self.o.distance_to_point(_plane.o))
        bisect.insort(self.offsets, (self.n.dot(_plane.o - self.o), _number, _plane.o))

    def possible_matches(self, _normal, _origin, _tolerance):
        # type: (pointvector.Vector3D, pointvector.Point3D, float) -> List[int]
        """Return the numbers of the Planes with an origin within tolerance of the plane given."""
        # -- The offsets are measured along self.n, not _normal. The two measures differ by, at most, the
        # -- distance between the origins multiplied by the distance between the normals.
        limit = _tolerance + _ROUNDING_MARGIN
        distance = self.radius + self.o.distance_to_point(_origin)
        reach = limit + distance * (_normal - self.n).magnitude
        offset = self.n.dot(_origin - self.o)
        start = bisect.bisect_left(self.offsets, (offset - reach,))
        end = bisect.bisect_left(self.offsets, (offset + reach, float("inf")))

        # -- Many Planes are left if the normals are close but not equal, so keep this test as short as possible.
        x, y, z = _normal.x, _normal.y, _normal.z
        k = _normal.dot(_origin)
        return [i for _, i, o in self.offsets[start:end] if abs(x * o.x + y * o.y + z * o.z - k) <= limit]


def sort_hb_faces_by_co_planar(_faces, _tolerance, _angle_tolerance_radians):
    # type: (List[T], float, float) -> List[List[T]]
    """Group HB-Faces with their co-planar neighbors.

    Each face is compared with the first face of each group, and joins the earliest group it matches.

    The time grows roughly in line with the number of faces, except for faces which are nearly parallel but
    not co-planar (such as gently sloping terrain). For those it still grows with the square of the number.

    Arguments:
    ----------
        * _faces (List[Face | Shade]): A list of HB-Faces to sort.
        * _tolerance (float): The tolerance value for co-planarity test, in model units.
        * _angle_tolerance_radians (float): The tolerance for co-planarity, in radians.

    Returns:
    --------
        * List[List[Face | Shade]]: A list of lists of HB-Faces that are co-planar.
    """
    logger.debug(
        "sort_hb_faces_by_co_planar(_faces=[{}], _tolerance={:.4f}, _angle_tolerance_radians={:.4f})".format(
            len(_faces), _tolerance, _angle_tolerance_radians
        )
    )

    index = _PlaneIndex(_tolerance, _angle_tolerance_radians)
    groups = []  # type: List[List[T]]
    for face in _faces:
        plane = face.geometry.plane
        for i in index.possible_matches(plane):
            if plane.is_coplanar_tolerance(index.planes[i], _tolerance, _angle_tolerance_radians):
                groups[i].append(face)
                break
        else:
            index.add(plane)
            groups.append([face])

    logger.debug("Returning: [{}] Groups".format(len(groups)))
    return groups


def points_are_coincident(_pt1, _pt2, _tolerance):
    # type: (pointvector.Point3D, pointvector.Point3D, float) -> bool
    """Return True if two Point3D objects are coincident within the tolerance."""
    return _pt1.distance_to_point(_pt2) < _tolerance


def _has_vertex_on(_hb_face, _other, _tolerance):
    # type: (face.Face, face.Face, float) -> bool
    """Return True if any vertex of the other HB-Face is on the first one, or at one of its vertices."""
    for v in _other.vertices:
        if _hb_face.geometry.is_point_on_face(v, _tolerance):
            return True
        elif any([points_are_coincident(v, v2, _tolerance) for v2 in _hb_face.vertices]):
            return True
    return False


def hb_faces_are_touching(_face_2, _face_1, _tolerance):
    # type: (face.Face, face.Face, float) -> bool
    """Return True if the faces are 'touching' one another within the tolerance, in either order.

    Faces are touching if either one has a vertex on the other.
    """
    return _has_vertex_on(_face_2, _face_1, _tolerance) or _has_vertex_on(_face_1, _face_2, _tolerance)


def _vertex_bounds(_hb_face):
    # type: (face.Face) -> List[Tuple[float, float]]
    """Return the (min, max) of an HB-Face's vertices in x, y and z.

    Face3D.min and .max are not the same: for a face with holes, Ladybug moves the vertices onto the
    face's plane, but measures .min and .max from the boundary as it was before.
    """
    vertices = _hb_face.vertices
    return [(min(c), max(c)) for c in ([v.x for v in vertices], [v.y for v in vertices], [v.z for v in vertices])]


class _VertexIndex(object):
    """Finds the few HB-Faces which might have a vertex on another, without testing them all.

    The vertices of the HB-Faces are stored in the cells of a 3D grid. The search may return HB-Faces without a
    vertex on the one given, but never leaves out one which has: _has_vertex_on() always makes the decision.
    """

    def __init__(self, _hb_faces, _tolerance):
        # type: (List[face.Face], float) -> None
        self.tolerance = _tolerance
        sizes = [max(c_max - c_min for c_min, c_max in _vertex_bounds(f)) for f in _hb_faces]
        # -- About the size of one face, so that a typical search covers only a few cells
        self.cell_size = max(sum(sizes) / max(len(sizes), 1), _tolerance) or 1.0
        self.cells = defaultdict(set)  # type: Dict[Tuple[int, int, int], Set[int]]
        for i, hb_face in enumerate(_hb_faces):
            for v in hb_face.vertices:
                self.cells[tuple(int(math.floor(c / self.cell_size)) for c in (v.x, v.y, v.z))].add(i)

    def possible_neighbors(self, _hb_face):
        # type: (face.Face) -> Set[int]
        """Return the numbers of the HB-Faces with a vertex on or near the one given."""
        # -- The touching test flattens a face onto its plane, so allow for vertices which are not on it.
        plane = _hb_face.geometry.plane
        reach = self.tolerance + _ROUNDING_MARGIN + max(plane.distance_to_point(v) for v in _hb_face.vertices)
        x_cells, y_cells, z_cells = [
            _cell_range(c_min - reach, c_max + reach, self.cell_size) for c_min, c_max in _vertex_bounds(_hb_face)
        ]
        numbers = set()  # type: Set[int]
        if len(x_cells) * len(y_cells) * len(z_cells) < len(self.cells):
            for x in x_cells:
                for y in y_cells:
                    for z in z_cells:
                        numbers.update(self.cells.get((x, y, z), ()))
        else:  # -- A face much larger than the others: quicker to look through the cells in use.
            for (x, y, z), cell_numbers in self.cells.items():
                if x_cells[0] <= x <= x_cells[-1] and y_cells[0] <= y <= y_cells[-1] and z_cells[0] <= z <= z_cells[-1]:
                    numbers.update(cell_numbers)
        return numbers


def find_connected_HB_Faces(_hb_faces, _tolerance):
    # type: (List[face.Face], float) -> List[List[face.Face]]
    """Find groups of connected (touching) HB-Faces.

    The groups do not depend on the order of the faces. They are returned in the order of their first face, and
    the faces of each group are in the order they were given.

    Arguments:
    ----------
        * _hb_faces (List[Face | Shade]): A list of Honeybee faces or shades to search.
        * _tolerance (float): Distance tolerance for the touching test, in model units.

    Returns:
    --------
        * List[List[Face | Shade]]: Groups of connected faces.
    """
    logger.debug("find_connected_HB_Faces(_hb_faces=[{}], _tolerance={:.4f})".format(len(_hb_faces), _tolerance))

    index = _VertexIndex(_hb_faces, _tolerance)
    links = list(range(len(_hb_faces)))  # -- Each face links to an earlier face of its group, the first to itself

    def first_of_group(_i):
        # type: (int) -> int
        while links[_i] != _i:
            links[_i] = links[links[_i]]  # -- Shorten the way for the next search
            _i = links[_i]
        return _i

    for i, hb_face in enumerate(_hb_faces):
        # -- Only finds the faces with a vertex on this one. If it is the other way around, the pair is found from
        # -- the other face. So all touching pairs are found, whatever the order of the faces.
        first = first_of_group(i)
        for j in index.possible_neighbors(hb_face):
            if links[j] == first:
                continue  # -- Already in the same group, as most are if many faces meet at one point
            other_first = first_of_group(j)
            if other_first != first and _has_vertex_on(hb_face, _hb_faces[j], _tolerance):
                first, other_first = min(first, other_first), max(first, other_first)
                links[other_first] = first

    components = []  # type: List[List[face.Face]]
    component_numbers = {}  # type: Dict[int, int]
    for i, hb_face in enumerate(_hb_faces):
        first = first_of_group(i)
        if first == i:
            component_numbers[i] = len(components)
            components.append([])
        components[component_numbers[first]].append(hb_face)

    logger.debug("Returning: [{}] Groups".format(len(components)))
    return components


def group_hb_faces(_hb_faces, _tolerance, _angle_tolerance_degrees):
    # type: (Sequence[T], float, float) -> List[List[T]]
    """Sort HB-Faces into groups of similar, co-planar, connected faces.

    Groups by face type first, then by co-planarity, then by connectivity.

    Arguments:
    ----------
        * _hb_faces (List[Face | Shade]): A list of HB-Faces to sort.
        * _tolerance (float): The tolerance value for co-planarity test, in model units.
        * _angle_tolerance_degrees (float): The tolerance for co-planarity, in degrees.

    Returns:
    --------
        * List[List[Face | Shade]]: Groups of similar, co-planar, connected faces.
    """
    logger.debug("group_hb_faces()")

    face_groups_by_type = sort_hb_faces_by_type(_hb_faces)

    face_groups_coplanar = []
    angle_tolerance_radians = math.radians(_angle_tolerance_degrees)
    for face_group in face_groups_by_type:
        face_groups_coplanar.extend(sort_hb_faces_by_co_planar(face_group, _tolerance, angle_tolerance_radians))

    face_groups_connected = []
    for face_group in face_groups_coplanar:
        face_groups_connected.extend(find_connected_HB_Faces(face_group, _tolerance))

    return face_groups_connected
