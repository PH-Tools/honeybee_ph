# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Tools for working with Honeybee.face.Face objects."""

import bisect
import logging
import math
from collections import defaultdict

try:
    from typing import Dict, Iterable, List, Sequence, Set, Tuple, TypeVar, Union
except ImportError:
    pass  # IronPython 2.7

try:
    T = TypeVar("T", bound="Union[face.Face, shade.Shade]")
    _XYZ = Tuple[float, float, float]
    _Edge = Tuple[_XYZ, _XYZ]
    _Bounds = Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]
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


def _is_inside_polygon(_x, _y, _vertices):
    # type: (float, float, Sequence[pointvector.Point2D]) -> bool
    """Return True if a point is inside a polygon. It may be either for a point exactly on the outline.

    Ladybug's Polygon2D.is_point_inside() is not used, since it can return True for a point far outside of the
    polygon, if the ray which it follows from the point goes exactly through a vertex.
    """
    inside = False
    previous = _vertices[-1]
    for v in _vertices:
        # -- Each vertex is either above the point or not, so an edge is never counted twice at its vertex
        if (v.y > _y) != (previous.y > _y):
            if _x < v.x + (previous.x - v.x) * (_y - v.y) / (previous.y - v.y):
                inside = not inside
        previous = v
    return inside


def _edges(_hb_face):
    # type: (face.Face) -> List[_Edge]
    """Return the start and end of each edge of an HB-Face, with the edges of its holes."""
    geometry = _hb_face.geometry
    segments = list(geometry.boundary_segments)
    for hole in geometry.hole_segments or ():
        segments.extend(hole)
    return [((s.p1.x, s.p1.y, s.p1.z), (s.p2.x, s.p2.y, s.p2.z)) for s in segments]


def _bounds(_points):
    # type: (Iterable[_XYZ]) -> _Bounds
    """Return the (min, max) of some points in x, y and z."""
    return tuple((min(c), max(c)) for c in zip(*_points))  # type: ignore


def _bounds_overlap(_bounds_1, _bounds_2, _distance):
    # type: (_Bounds, _Bounds, float) -> bool
    """Return True if two boxes overlap, or are no further apart than the distance in x, y and z."""
    for (min_1, max_1), (min_2, max_2) in zip(_bounds_1, _bounds_2):
        if min_1 > max_2 + _distance or min_2 > max_1 + _distance:
            return False
    return True


def _face_bounds(_hb_face, _tolerance):
    # type: (face.Face, float) -> _Bounds
    """Return the (min, max) of an HB-Face in x, y and z, with a margin which includes all that it can touch."""
    # -- Take the vertices and the edges. For a face with holes, Ladybug moves the vertices onto the face's
    # -- plane, but not the edges.
    points = [(v.x, v.y, v.z) for v in _hb_face.vertices]
    points.extend(p for edge in _edges(_hb_face) for p in edge)
    # -- The touching test flattens a face onto its plane, so allow for vertices which are not on it.
    plane = _hb_face.geometry.plane
    margin = _tolerance + 2 * _ROUNDING_MARGIN + max(plane.distance_to_point(v) for v in _hb_face.vertices)
    return tuple((c_min - margin, c_max + margin) for c_min, c_max in _bounds(points))  # type: ignore


def _has_vertex_on(_hb_face, _other, _tolerance):
    # type: (face.Face, face.Face, float) -> bool
    """Return True if any vertex of the other HB-Face is inside the first one, or at one of its vertices."""
    plane = _hb_face.geometry.plane
    polygon_vertices = _hb_face.geometry.polygon2d.vertices
    (min_x, max_x), (min_y, max_y), (min_z, max_z) = _face_bounds(_hb_face, _tolerance)
    for v in _other.vertices:
        if not (min_x <= v.x <= max_x and min_y <= v.y <= max_y and min_z <= v.z <= max_z):
            continue  # -- Quicker than comparing it with each vertex of a detailed face
        if plane.distance_to_point(v) <= _tolerance:
            v_2d = plane.xyz_to_xy(v)
            if _is_inside_polygon(v_2d.x, v_2d.y, polygon_vertices):
                return True
        if any([points_are_coincident(v, v2, _tolerance) for v2 in _hb_face.vertices]):
            return True
    return False


def _point_is_near_edge(_point, _edge, _tolerance):
    # type: (_XYZ, _Edge, float) -> bool
    """Return True if a point is within the tolerance of an edge."""
    (x, y, z), ((x1, y1, z1), (x2, y2, z2)) = _point, _edge
    ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
    wx, wy, wz = x - x1, y - y1, z - z1
    length_squared = ux * ux + uy * uy + uz * uz
    t = (wx * ux + wy * uy + wz * uz) / length_squared if length_squared else 0.0
    t = max(0.0, min(1.0, t))
    dx, dy, dz = wx - t * ux, wy - t * uy, wz - t * uz
    return dx * dx + dy * dy + dz * dz <= _tolerance * _tolerance


def _edges_cross(_edge_1, _edge_2, _tolerance):
    # type: (_Edge, _Edge, float) -> bool
    """Return True if two edges pass each other within the tolerance, somewhere between their ends."""
    (x1, y1, z1), (x2, y2, z2) = _edge_1
    (x3, y3, z3), (x4, y4, z4) = _edge_2
    ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
    vx, vy, vz = x4 - x3, y4 - y3, z4 - z3
    wx, wy, wz = x3 - x1, y3 - y1, z3 - z1
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    n_squared = nx * nx + ny * ny + nz * nz
    if n_squared == 0.0:
        return False  # -- Parallel: if they are near each other, one of their ends is
    s = (wy * vz - wz * vy) * nx + (wz * vx - wx * vz) * ny + (wx * vy - wy * vx) * nz
    t = (wy * uz - wz * uy) * nx + (wz * ux - wx * uz) * ny + (wx * uy - wy * ux) * nz
    if not (0.0 <= s <= n_squared and 0.0 <= t <= n_squared):
        return False
    distance = wx * nx + wy * ny + wz * nz  # -- Multiplied by the length of n
    return distance * distance <= _tolerance * _tolerance * n_squared


def _have_touching_edges(_hb_face_1, _hb_face_2, _tolerance):
    # type: (face.Face, face.Face, float) -> bool
    """Return True if any edge of one HB-Face is within the tolerance of any edge of the other."""
    edges_1, edges_2 = _edges(_hb_face_1), _edges(_hb_face_2)
    # -- Leave out the edges which are not near the other face, since each edge is compared with each other one
    bounds_1, bounds_2 = [_bounds([p for edge in edges for p in edge]) for edges in (edges_1, edges_2)]
    edges_1 = [(e, b) for e, b in ((e, _bounds(e)) for e in edges_1) if _bounds_overlap(b, bounds_2, _tolerance)]
    edges_2 = [(e, b) for e, b in ((e, _bounds(e)) for e in edges_2) if _bounds_overlap(b, bounds_1, _tolerance)]
    for edge_1, edge_bounds_1 in edges_1:
        for edge_2, edge_bounds_2 in edges_2:
            if _bounds_overlap(edge_bounds_1, edge_bounds_2, _tolerance) and (
                any(_point_is_near_edge(p, edge_2, _tolerance) for p in edge_1)
                or any(_point_is_near_edge(p, edge_1, _tolerance) for p in edge_2)
                or _edges_cross(edge_1, edge_2, _tolerance)
            ):
                return True
    return False


def hb_faces_are_touching(_face_2, _face_1, _tolerance):
    # type: (face.Face, face.Face, float) -> bool
    """Return True if the faces are 'touching' one another within the tolerance, in either order.

    Faces are touching if a vertex of either one is on the other, or if any of their edges meet or cross.
    """
    # -- Faces exactly the tolerance apart are touching, whichever way the distance is rounded
    tolerance = _tolerance + _ROUNDING_MARGIN
    return (
        _has_vertex_on(_face_2, _face_1, tolerance)
        or _has_vertex_on(_face_1, _face_2, tolerance)
        or _have_touching_edges(_face_1, _face_2, tolerance)
    )


class _BoundsIndex(object):
    """Finds the few HB-Faces which might touch another, without testing them all.

    The box around each HB-Face is stored in the cells of a 3D grid. There is one grid for each size of face, with
    cells at least as large as the face, so that a box is never in more than 8 cells. The search may return HB-Faces
    which do not touch, but never leaves out one which does: hb_faces_are_touching() always makes the decision.
    """

    def __init__(self, _hb_faces, _tolerance):
        # type: (List[face.Face], float) -> None
        self.bounds = [_face_bounds(f, _tolerance) for f in _hb_faces]
        # -- Each grid is numbered by the power of 2 which is its cell size
        self.grid_numbers = [math.frexp(max(b_max - b_min for b_min, b_max in b))[1] for b in self.bounds]
        self.grids = {}  # type: Dict[int, Dict[Tuple[int, int, int], List[int]]]
        for i, grid_number in enumerate(self.grid_numbers):
            grid = self.grids.setdefault(grid_number, defaultdict(list))
            for cell in self._cells(i, grid_number):
                grid[cell].append(i)

    def _cells(self, _number, _grid_number):
        # type: (int, int) -> List[Tuple[int, int, int]]
        """Return the cells of a grid which the box of an HB-Face is in."""
        cell_size = 2.0**_grid_number
        x_cells, y_cells, z_cells = [_cell_range(b_min, b_max, cell_size) for b_min, b_max in self.bounds[_number]]
        return [(x, y, z) for x in x_cells for y in y_cells for z in z_cells]

    def possible_neighbors(self, _number):
        # type: (int) -> Set[int]
        """Return the numbers of the HB-Faces which might touch the one given, except those in a finer grid.

        So a pair of HB-Faces is found from the smaller one, or from both if they are in the same grid.
        """
        numbers = set()  # type: Set[int]
        for grid_number, grid in self.grids.items():
            if grid_number >= self.grid_numbers[_number]:
                for cell in self._cells(_number, grid_number):
                    numbers.update(grid.get(cell, ()))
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

    index = _BoundsIndex(_hb_faces, _tolerance)
    links = list(range(len(_hb_faces)))  # -- Each face links to an earlier face of its group, the first to itself

    def first_of_group(_i):
        # type: (int) -> int
        while links[_i] != _i:
            links[_i] = links[links[_i]]  # -- Shorten the way for the next search
            _i = links[_i]
        return _i

    for i, hb_face in enumerate(_hb_faces):
        first = first_of_group(i)
        for j in index.possible_neighbors(i):
            if links[j] == first:
                continue  # -- Already in the same group, as most are if many faces meet at one point
            if not _bounds_overlap(index.bounds[i], index.bounds[j], 0.0):
                continue
            other_first = first_of_group(j)
            if other_first != first and hb_faces_are_touching(hb_face, _hb_faces[j], _tolerance):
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
