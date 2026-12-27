# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Tools for working with Ladybug.geometry2d.Polygon2D objects."""

import logging
import math
from collections import defaultdict
from copy import copy

try:
    from typing import Dict, List, Optional, Set, Tuple
except ImportError:
    pass  # Python 2.7

try:
    from ladybug_geometry import boolean
    from ladybug_geometry.geometry2d.pointvector import Point2D, Vector2D
    from ladybug_geometry.geometry2d.polygon import Polygon2D
    from ladybug_geometry.geometry3d.face import Face3D
    from ladybug_geometry.geometry3d.plane import Plane
except ImportError as e:
    raise ImportError("Failed to import ladybug_geometry: " + str(e))

try:
    from honeybee_ph_utils import vector3d_tools
except ImportError as e:
    raise ImportError("Failed to import honeybee_ph_utils: " + str(e))

logger = logging.getLogger(__name__)

# -- Added to the search distance for nearby polygons, so that rounding does not hide one. Larger than the
# -- rounding error of any coordinate a building model would have.
_ROUNDING_MARGIN = 1e-6

# -- A group with no more polygons than this goes straight to Ladybug, which needs less than a second for it.
_MAX_POLYGONS_FOR_LADYBUG = 100

# -- In a larger group, a part with no more polygons than this is joined one by one.
_MAX_POLYGONS_PER_UNION = 16


def counterclockwise_angle_between_2_Planes(_plane1, _plane2, _tolerance):
    # type: (Plane, Plane, float) -> float
    """Return the counterclockwise angle (in radians) between two Plane's X-Axes.

    Arguments:
    ----------
        * _plane1 (Plane): The reference plane.
        * _plane2 (Plane): The target plane (must share the same normal).
        * _tolerance (float): Tolerance for normal-vector equality check.

    Returns:
    --------
        * float: Counterclockwise angle in radians.
    """

    if not vector3d_tools.vector_equal(_plane1.n, _plane2.n, _tolerance):
        msg = (
            "Error: Cannot calculate the angle between planes with different normal vectors ."
            "Normal vector: {} is not equal to: {}".format(_plane1.n, _plane2.n)
        )
        raise Exception(msg)

    angle_in_radians = vector3d_tools.angle_between_2D_vectors(_plane1.x, _plane2.x)

    # Convert radians to degrees
    angle_degrees = math.degrees(angle_in_radians)

    # Determine the sign of the angle using the cross product
    cross_prod = vector3d_tools.cross_product(_plane1.x, _plane2.x)
    if vector3d_tools.dot_product(cross_prod, _plane1.n) < 0:
        angle_degrees = 360 - angle_degrees

    return math.radians(angle_degrees)


def move_vector_between_two_points(_point1, _point2):
    # type: (Point2D, Point2D) -> Vector2D
    """Return a Vector2D from _point1 to _point2."""

    mv_x = _point1.x - _point2.x
    mv_y = _point1.y - _point2.y
    move_vec = Vector2D(mv_x, mv_y)  # type: ignore
    return move_vec


def translate_polygon2D(_polygon2D, _starting_plane, _target_plane, _tolerance):
    # type: (Polygon2D, Plane, Plane, float) -> Polygon2D
    """Translate (move, rotate) one Polygon2D from its own Plane into another.

    Arguments:
    ----------
        * _polygon2D (Polygon2D): The polygon to transform.
        * _starting_plane (Plane): The plane the polygon currently lives in.
        * _target_plane (Plane): The plane to move the polygon into.
        * _tolerance (float): Tolerance for plane-normal equality check.

    Returns:
    --------
        * Polygon2D: The transformed polygon in the target plane's 2D space.
    """

    # ------------------------------------------------------------------------
    # -- Create a Vector2D from the Polygon2D's origin to the _new_plane's
    # -- origin within the new-plane's space.
    target_plane_origin_pt = copy(_target_plane.xyz_to_xy(_target_plane.o))
    polygon2D_origin_pt_in_target_plane_space = copy(_target_plane.xyz_to_xy(_starting_plane.o))

    # ------------------------------------------------------------------------
    # -- Move the starting Polygon2D into the _new_plane's space
    move_vec = move_vector_between_two_points(polygon2D_origin_pt_in_target_plane_space, target_plane_origin_pt)
    moved_polygon2D = _polygon2D.move(move_vec)

    # ------------------------------------------------------------------------
    # -- Rotate the moved Polygon2D to align with the _new_plane's space
    angle_in_radians = counterclockwise_angle_between_2_Planes(
        _target_plane,
        _starting_plane,
        _tolerance,
    )
    rotated_polygon = moved_polygon2D.rotate(angle=angle_in_radians, origin=polygon2D_origin_pt_in_target_plane_space)

    return rotated_polygon


def get_lbt_Face3D_polygon2Ds(_lbt_face3Ds):
    # type: (List[Face3D]) -> List[Polygon2D]
    """Return the LBT-Face3D Polygon2Ds."""

    return [copy(f.polygon2d) for f in _lbt_face3Ds]


def get_lbt_Face3D_planes(_lbt_face3Ds):
    # type: (List[Face3D]) -> List[Plane]
    """Return the LBT-Face3D Planes."""

    return [copy(f.plane) for f in _lbt_face3Ds]


def merge_polygon_2ds(_lbt_polygon_2ds, _tolerance):
    # type: (List[Polygon2D], float) -> List[Polygon2D]
    """Merge together a list of Polygon2Ds via boolean union.

    Arguments:
    ----------
        * _lbt_polygon_2ds (List[Polygon2D]): Polygons to merge.
        * _tolerance (float): Boolean-union tolerance.

    Returns:
    --------
        * List[Polygon2D]: Merged polygons, or the originals if union fails.
    """

    try:
        merged_polygon2Ds = Polygon2D.boolean_union_all(_lbt_polygon_2ds, _tolerance)
    except Exception:
        merged_polygon2Ds = _lbt_polygon_2ds

    return merged_polygon2Ds


class _VertexLabels(object):
    """Gives the same label to vertices which differ only by a rounding error."""

    def __init__(self, _distance):
        # type: (float) -> None
        self.distance = _distance
        self.cells = {}  # type: Dict[Tuple[int, int], Tuple[float, float]]

    def get(self, _x, _y):
        # type: (float, float) -> Tuple[float, float]
        """Return the label of a vertex: the coordinates of the first one which was found there."""
        cell_x, cell_y = int(math.floor(_x / self.distance)), int(math.floor(_y / self.distance))
        for i in (0, -1, 1):
            for j in (0, -1, 1):
                label = self.cells.get((cell_x + i, cell_y + j))
                if label and abs(label[0] - _x) < self.distance and abs(label[1] - _y) < self.distance:
                    return label
        self.cells[(cell_x, cell_y)] = (_x, _y)
        return _x, _y


class _Outline(object):
    """A Polygon2D, and what is needed to find quickly whether another one can change it."""

    def __init__(self, _polygon2D, _labels, _tolerance):
        # type: (Polygon2D, _VertexLabels, float) -> None
        self.polygon = _polygon2D
        self.tolerance = _tolerance
        # -- Ladybug compares the x and y of two vertices, so they can be a little further apart than the tolerance
        self.reach = _tolerance * 1.5 + _ROUNDING_MARGIN
        self.points = [(v.x, v.y) for v in _polygon2D.vertices]
        self.labels = [_labels.get(x, y) for x, y in self.points]
        self.point_by_label = dict(zip(self.labels, self.points))
        self.unique_labels = set(self.labels)
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        self.bounds = (min(xs), min(ys), max(xs), max(ys))
        self._edges = None  # type: Optional[List[Tuple[float, float, float, float, float]]]
        self._clear_labels = None  # type: Optional[Set[Tuple[float, float]]]

    @property
    def edges(self):
        # type: () -> List[Tuple[float, float, float, float, float]]
        """The start (x, y), the direction (x, y) and the squared length of each edge."""
        if self._edges is None:
            self._edges = []
            for (x1, y1), (x2, y2) in zip(self.points, self.points[1:] + self.points[:1]):
                self._edges.append((x1, y1, x2 - x1, y2 - y1, (x2 - x1) ** 2 + (y2 - y1) ** 2))
        return self._edges

    @property
    def clear_labels(self):
        # type: () -> Set[Tuple[float, float]]
        """The labels of the vertices with no other part of the outline near them, except their own two edges.

        A vertex of another polygon at the same place can only be snapped to this vertex, and adds no vertex.
        """
        if self._clear_labels is None:
            self._clear_labels = set()
            count = len(self.points)
            limit = (self.tolerance + self.reach) ** 2
            for i, (x, y) in enumerate(self.points):
                others = [k for k in range(count) if k != i and k != (i - 1) % count]
                neighbors = (self.points[i - 1], self.points[(i + 1) % count])
                if all((x - n[0]) ** 2 + (y - n[1]) ** 2 > limit for n in neighbors) and not any(
                    _squared_distance(x, y, self.edges[k]) <= limit for k in others
                ):
                    self._clear_labels.add(self.labels[i])
        return self._clear_labels

    def is_near_any(self, _points):
        # type: (List[Tuple[float, float]]) -> bool
        """Return True if any of the points is within reach of an edge."""
        if not _points:
            return False
        x_min, y_min, x_max, y_max = self.bounds
        reach, limit = self.reach, self.reach**2
        for x, y in _points:
            if x < x_min - reach or x > x_max + reach or y < y_min - reach or y > y_max + reach:
                continue
            if any(_squared_distance(x, y, edge) <= limit for edge in self.edges):
                return True
        return False

    def can_get_vertex_from(self, _other):
        # type: (_Outline) -> bool
        """Return True if a vertex of the other outline might be added to an edge of this one."""
        points = [_other.point_by_label[k] for k in _other.unique_labels - self.clear_labels]
        if not self.is_near_any(points):
            return False
        # -- Ladybug adds no vertex within the tolerance of one which is there already
        limit = (self.tolerance * 0.999) ** 2
        clear_points = [self.point_by_label[k] for k in self.clear_labels]
        return self.is_near_any(
            [(x, y) for x, y in points if not any((x - a) ** 2 + (y - b) ** 2 <= limit for a, b in clear_points)]
        )

    def snapped_to(self, _other):
        # type: (_Outline) -> Polygon2D
        """Return the same as _other.polygon.snap_to_polygon(self.polygon)."""
        if _other.is_near_any([self.point_by_label[k] for k in self.unique_labels - _other.clear_labels]):
            return _other.polygon.snap_to_polygon(self.polygon, self.tolerance)
        shared = self.unique_labels & _other.clear_labels
        # -- Look at every vertex: two of them can have the same label
        if all(p == _other.point_by_label[k] for k, p in zip(self.labels, self.points) if k in shared):
            return self.polygon
        points = [_other.point_by_label[k] if k in shared else p for k, p in zip(self.labels, self.points)]
        return Polygon2D([Point2D(x, y) for x, y in points])


def _squared_distance(_x, _y, _edge):
    # type: (float, float, Tuple[float, float, float, float, float]) -> float
    """Return the squared distance from a point to an edge of an _Outline."""
    x1, y1, dx, dy, length_squared = _edge
    along = ((_x - x1) * dx + (_y - y1) * dy) / length_squared if length_squared else 0.0
    along = max(0.0, min(1.0, along))
    return (x1 + along * dx - _x) ** 2 + (y1 + along * dy - _y) ** 2


def _later_neighbors(_outlines, _index):
    # type: (List[_Outline], int) -> List[int]
    """Return the index of each outline after the one given whose bounds are within reach of it, in order."""
    reach = _outlines[_index].reach
    x_min, y_min, x_max, y_max = _outlines[_index].bounds
    x_min, y_min, x_max, y_max = x_min - reach, y_min - reach, x_max + reach, y_max + reach
    bounds = [o.bounds for o in _outlines[_index + 1 :]]
    return [
        i
        for i, b in enumerate(bounds, _index + 1)
        if b[0] <= x_max and b[2] >= x_min and b[1] <= y_max and b[3] >= y_min
    ]


def _preprocess_polygons(_polygon2Ds, _tolerance):
    # type: (List[Polygon2D], float) -> List[boolean.BooleanPolygon]
    """Return the same as Polygon2D.preprocess_polygons_for_boolean(), but skip pairs which cannot change each other.

    Ladybug's result can depend on the last digit of a coordinate, so no vertex is moved which Ladybug would not move.
    """
    # -- Not in every version of Ladybug which this package allows, so not imported with the others
    from ladybug_geometry.util import rounding_tolerance

    polygons = []  # type: List[Polygon2D]
    for polygon in _polygon2Ds:
        try:
            polygons.append(polygon.remove_colinear_vertices(_tolerance))
        except AssertionError:
            pass  # -- Narrower than the tolerance
    if len(polygons) <= 1:
        return []

    labels = _VertexLabels(_tolerance * _ROUNDING_MARGIN)
    outlines = [_Outline(p, labels, _tolerance) for p in polygons]

    # -- The order matters in both loops: each change to a polygon is seen by the pairs which follow.
    for i in range(len(outlines)):
        for j in _later_neighbors(outlines, i):
            a, b = outlines[i], outlines[j]
            if a.can_get_vertex_from(b) or b.can_get_vertex_from(a):
                polygon_a, polygon_b = Polygon2D.intersect_segments(a.polygon, b.polygon, _tolerance)
                outlines[i] = _Outline(polygon_a, labels, _tolerance)
                outlines[j] = _Outline(polygon_b, labels, _tolerance)
    for i in range(len(outlines)):
        for j in _later_neighbors(outlines, i):
            polygon = outlines[j].snapped_to(outlines[i])
            if polygon is not outlines[j].polygon:
                outlines[j] = _Outline(polygon, labels, _tolerance)

    digits, base = rounding_tolerance(_tolerance / 100.0)
    return [
        boolean.BooleanPolygon(
            [[(base * round(x / base, digits), base * round(y / base, digits)) for x, y in o.points]]
        )
        for o in outlines
    ]


def _are_closed(_segments, _tolerance):
    # type: (List[boolean._Segment], float) -> bool
    """Return True if the segments form closed outlines. Ladybug leaves out an outline with a gap in it."""
    # -- An even number of segments meets at each point of a closed outline
    counts = defaultdict(int)  # type: Dict[Tuple[float, float], int]
    for segment in _segments:
        for p in (segment.start, segment.end):
            counts[(p.x, p.y)] += 1

    # -- The points which are left must be pairs which differ by a rounding error
    remaining = sorted(p for p, count in counts.items() if count % 2)
    while remaining:
        x, y = remaining.pop()
        for k in range(len(remaining) - 1, -1, -1):
            if x - remaining[k][0] >= _tolerance:
                return False
            if abs(y - remaining[k][1]) < _tolerance:
                del remaining[k]
                break
        else:
            return False
    return True


def _union_one_by_one(_bool_polygons, _tolerance):
    # type: (List[boolean.BooleanPolygon], float) -> boolean._PolySegments
    """Return the segments around the union of the polygons, found as boolean.union_all() does."""
    union = boolean._segments(_bool_polygons[0], _tolerance)
    for polygon in _bool_polygons[1:]:
        segments = boolean._segments(polygon, _tolerance)
        union = boolean._select_union(boolean._combine(union, segments, _tolerance))
    return union


def _union_halves(_bool_polygons, _tolerance):
    # type: (List[boolean.BooleanPolygon], float) -> boolean._PolySegments
    """Return the segments around the union of the polygons, found by splitting them in half by position.

    The halves are joined as segments and not as finished outlines. A finished outline leaves out the vertices
    which are almost on a straight line, and then no longer matches the polygons next to it.
    """
    # -- Split across the longer direction, so that the halves share as short an edge as possible
    centers_x, centers_y = [], []  # type: List[float], List[float]
    for polygon in _bool_polygons:
        xs, ys = [p.x for p in polygon.regions[0]], [p.y for p in polygon.regions[0]]
        centers_x.append(min(xs) + max(xs))
        centers_y.append(min(ys) + max(ys))
    centers = centers_x if max(centers_x) - min(centers_x) >= max(centers_y) - min(centers_y) else centers_y
    order = sorted(range(len(centers)), key=lambda i: centers[i])
    middle = len(order) // 2
    low, high = [
        _union_segments([_bool_polygons[i] for i in sorted(half)], _tolerance)
        for half in (order[:middle], order[middle:])
    ]

    # -- Ladybug looks for the place of each new segment from the start of a sorted list. Adding the last ones
    # -- first keeps that search short.
    for half in (low, high):
        half.segments.sort(key=lambda s: (s.start.x, s.start.y), reverse=True)
    return boolean._select_union(boolean._combine(high, low, _tolerance))


def _union_segments(_bool_polygons, _tolerance):
    # type: (List[boolean.BooleanPolygon], float) -> boolean._PolySegments
    """Return the segments around the union of the polygons."""
    if len(_bool_polygons) > _MAX_POLYGONS_PER_UNION:
        # -- Details about as small as the tolerance can fail in one order and not in another. Only the part
        # -- which failed is done again, in Ladybug's order.
        try:
            union = _union_halves(_bool_polygons, _tolerance)
            if _are_closed(union.segments, _tolerance):
                return union
        except Exception as e:
            logger.debug("Union of {} polygons by halves failed: {}".format(len(_bool_polygons), e))
    return _union_one_by_one(_bool_polygons, _tolerance)


def _boolean_union_all(_polygon2Ds, _tolerance):
    # type: (List[Polygon2D], float) -> List[Polygon2D]
    """Return the same outlines as Polygon2D.boolean_union_all(), but much faster for a large group.

    A group of _MAX_POLYGONS_FOR_LADYBUG or fewer polygons is passed on to Ladybug.

    Ladybug adds the polygons one by one to an outline which keeps growing, so its time grows with about the cube
    of their number. In a larger group, polygons which overlap (and do not only touch) can give an outline which
    starts at another vertex, or outlines in another order.
    """
    if len(_polygon2Ds) <= _MAX_POLYGONS_FOR_LADYBUG:
        return Polygon2D.boolean_union_all(_polygon2Ds, _tolerance)
    try:
        bool_polygons = _preprocess_polygons(_polygon2Ds, _tolerance)
        if not bool_polygons:
            return []
        union_tolerance = _tolerance / 1000.0
        union = boolean._polygon(_union_segments(bool_polygons, union_tolerance), union_tolerance)
        return Polygon2D._from_bool_poly(union, _tolerance)
    except Exception as e:
        # -- Some of the functions used above are private to Ladybug, or are not in its older versions.
        logger.warning("Fast union of {} polygons failed. Using Ladybug's: {}".format(len(_polygon2Ds), e))
        return Polygon2D.boolean_union_all(_polygon2Ds, _tolerance)


def merge_lbt_face_polygons(_lbt_face3Ds, _tolerance):
    # type: (List[Face3D], float) -> List[Polygon2D]
    """Merge together the Polygon2Ds of a list of LBT-Face3Ds.

    Translates each Face3D's 2D polygon into a common reference plane,
    then performs a boolean union.

    Arguments:
    ----------
        * _lbt_face3Ds (List[Face3D]): The 3D faces whose 2D polygons to merge.
        * _tolerance (float): Boolean-union tolerance.

    Returns:
    --------
        * List[Polygon2D]: Merged polygons in the first face's plane space. If the union fails, the polygon of
            each face, in that same space. Empty if the faces cannot be merged: when they are not all in one
            plane, or when no more than one of them is wider than the tolerance.
    """

    reference_plane = _lbt_face3Ds[0].plane

    # -------------------------------------------------------------------------
    # -- Get all the LBT-Face3D Polygon2Ds in the same Plane-space
    translated_polygon2Ds = []  # type: List[Polygon2D]
    try:
        for polygon2D, plane in zip(get_lbt_Face3D_polygon2Ds(_lbt_face3Ds), get_lbt_Face3D_planes(_lbt_face3Ds)):
            translated_polygon2Ds.append(translate_polygon2D(polygon2D, plane, reference_plane, _tolerance))
    except Exception as e:
        logger.debug("Cannot merge {} faces which are not in one plane: {}".format(len(_lbt_face3Ds), e))
        return []

    # -------------------------------------------------------------------------
    # -- Try and merge all the new Polygon2Ds together into a single one.
    try:
        return _boolean_union_all(translated_polygon2Ds, _tolerance)
    except Exception as e:
        logger.debug("Union of {} polygons failed: {}".format(len(translated_polygon2Ds), e))
        return translated_polygon2Ds
