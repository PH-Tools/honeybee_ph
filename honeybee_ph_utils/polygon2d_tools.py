# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Tools for working with Ladybug.geometry2d.Polygon2D objects."""

import logging
import math
from copy import copy

try:
    from typing import List, Tuple
except ImportError:
    pass  # Python 2.7

try:
    from ladybug_geometry import boolean
    from ladybug_geometry.geometry2d.pointvector import Point2D, Vector2D
    from ladybug_geometry.geometry2d.polygon import Polygon2D
    from ladybug_geometry.geometry3d.face import Face3D
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.util import rounding_tolerance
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

# -- A group with no more polygons than this is joined one by one, just as Ladybug does it.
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


def _bounds(_polygon2D):
    # type: (Polygon2D) -> Tuple[float, float, float, float]
    """Return the (min-x, min-y, max-x, max-y) of a Polygon2D."""
    p_min, p_max = _polygon2D.min, _polygon2D.max
    return p_min.x, p_min.y, p_max.x, p_max.y


def _later_neighbors(_bounds_list, _index, _distance):
    # type: (List[Tuple[float, float, float, float]], int, float) -> List[int]
    """Return the index of each box after the one given which is within the distance of it, in order."""
    x_min, y_min, x_max, y_max = _bounds_list[_index]
    x_min, y_min, x_max, y_max = x_min - _distance, y_min - _distance, x_max + _distance, y_max + _distance
    return [
        i
        for i, b in enumerate(_bounds_list[_index + 1 :], _index + 1)
        if b[0] <= x_max and b[2] >= x_min and b[1] <= y_max and b[3] >= y_min
    ]


def _preprocess_polygons(_polygon2Ds, _tolerance):
    # type: (List[Polygon2D], float) -> List[boolean.BooleanPolygon]
    """Return the same as Polygon2D.preprocess_polygons_for_boolean(), but only compare polygons which are close."""
    polygons = []  # type: List[Polygon2D]
    for polygon in _polygon2Ds:
        try:
            polygons.append(polygon.remove_colinear_vertices(_tolerance))
        except AssertionError:
            pass  # -- Narrower than the tolerance

    # -- The order matters in both loops: each change to a polygon is seen by the pairs which follow.
    reach = _tolerance + _ROUNDING_MARGIN
    bounds = [_bounds(p) for p in polygons]
    for i in range(len(polygons)):
        for j in _later_neighbors(bounds, i, reach):
            polygons[i], polygons[j] = Polygon2D.intersect_segments(polygons[i], polygons[j], _tolerance)
    for i in range(len(polygons)):
        for j in _later_neighbors(bounds, i, reach):
            polygons[j] = polygons[i].snap_to_polygon(polygons[j], _tolerance)
            bounds[j] = _bounds(polygons[j])

    digits, base = rounding_tolerance(_tolerance / 100.0)
    return [
        boolean.BooleanPolygon(
            [[(base * round(v.x / base, digits), base * round(v.y / base, digits)) for v in p.vertices]]
        )
        for p in polygons
    ]


def _union_segments(_bool_polygons, _tolerance):
    # type: (List[boolean.BooleanPolygon], float) -> boolean._PolySegments
    """Return the segments around the union of the polygons, found by splitting them in half by position.

    The halves are joined as segments and not as finished outlines. A finished outline leaves out the vertices
    which are almost on a straight line, and then no longer matches the polygons next to it.
    """
    if len(_bool_polygons) <= _MAX_POLYGONS_PER_UNION:
        union = boolean._segments(_bool_polygons[0], _tolerance)
        for polygon in _bool_polygons[1:]:
            segments = boolean._segments(polygon, _tolerance)
            union = boolean._select_union(boolean._combine(union, segments, _tolerance))
        return union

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


def _boolean_union_all(_polygon2Ds, _tolerance):
    # type: (List[Polygon2D], float) -> List[Polygon2D]
    """Return the same outlines as Polygon2D.boolean_union_all(), but much faster for a large group.

    Ladybug adds the polygons one by one to an outline which keeps growing, so its time grows with about the cube
    of their number. For more than _MAX_POLYGONS_PER_UNION polygons which overlap (and do not only touch), an
    outline can start at another vertex, and the outlines can be in another order.
    """
    try:
        bool_polygons = _preprocess_polygons(_polygon2Ds, _tolerance)
        if len(bool_polygons) <= 1:
            return []
        union_tolerance = _tolerance / 1000.0
        union = boolean._polygon(_union_segments(bool_polygons, union_tolerance), union_tolerance)
        return Polygon2D._from_bool_poly(union, _tolerance)
    except Exception as e:
        # -- The functions used above are private to Ladybug, and might change.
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
        * List[Polygon2D]: Merged polygons in the first face's plane space.
    """

    lbt_face3D_polygon2Ds = get_lbt_Face3D_polygon2Ds(_lbt_face3Ds)
    lbt_face3D_planes = get_lbt_Face3D_planes(_lbt_face3Ds)
    reference_plane = _lbt_face3Ds[0].plane

    try:
        # ---------------------------------------------------------------------
        # -- Get all the LBT-Face3D Polygon2Ds in the same Plane-space
        translated_polygon2Ds = []  # type: List[Polygon2D]
        for face3D_poly_2D, face3D_plane in zip(lbt_face3D_polygon2Ds, lbt_face3D_planes):
            translated_polygon2Ds.append(translate_polygon2D(face3D_poly_2D, face3D_plane, reference_plane, _tolerance))

        # ---------------------------------------------------------------------
        # -- Try and merge all the new Polygon2Ds together into a single one.
        merged_polygon2Ds = _boolean_union_all(translated_polygon2Ds, _tolerance)
    except Exception:
        merged_polygon2Ds = list(lbt_face3D_polygon2Ds)

    return merged_polygon2Ds
