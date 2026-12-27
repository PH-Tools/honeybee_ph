# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Tools for working with Ladybug.geometry2d.Polygon2D objects."""

import logging
import math
from collections import defaultdict
from copy import copy

try:
    from typing import Callable, Dict, List, Tuple
except ImportError:
    pass  # Python 2.7

try:
    from ladybug_geometry import boolean
    from ladybug_geometry.geometry2d.line import LineSegment2D
    from ladybug_geometry.geometry2d.pointvector import Point2D, Vector2D
    from ladybug_geometry.geometry2d.polygon import Polygon2D
    from ladybug_geometry.geometry3d.face import Face3D
    from ladybug_geometry.geometry3d.plane import Plane
    from ladybug_geometry.intersection2d import closest_point2d_on_line2d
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

# -- For an outline with no more vertices than this, it is quicker to look at all of them.
_MAX_VERTICES_IN_ONE_SLICE = 8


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


class _Vertex(object):
    """A vertex of an _Outline, and the edge from it to the next vertex."""

    __slots__ = ("x", "y", "label", "next", "position")

    def __init__(self, _x, _y, _labels):
        # type: (float, float, _VertexLabels) -> None
        self.x = _x
        self.y = _y
        self.label = _labels.get(_x, _y)
        self.next = self  # type: _Vertex
        self.position = 0

    def distance_to(self, _x, _y):
        # type: (float, float) -> float
        """Return the distance from the vertex to a point."""
        return math.sqrt((self.x - _x) ** 2 + (self.y - _y) ** 2)

    def edge_is_within(self, _distance, _x, _y):
        # type: (float, float, float) -> bool
        """Return True if the edge comes within the distance of a point. Only exact to about a rounding error."""
        dx, dy = self.next.x - self.x, self.next.y - self.y
        length_squared = dx * dx + dy * dy
        along = ((_x - self.x) * dx + (_y - self.y) * dy) / length_squared if length_squared else 0.0
        along = max(0.0, min(1.0, along))
        return (self.x + along * dx - _x) ** 2 + (self.y + along * dy - _y) ** 2 <= _distance**2

    def closest_on_edge(self, _x, _y):
        # type: (float, float) -> Tuple[Point2D, float]
        """Return the closest point on the edge to a point, and its distance, both exactly as Ladybug finds them."""
        point = Point2D(_x, _y)
        edge = LineSegment2D.from_end_points(Point2D(self.x, self.y), Point2D(self.next.x, self.next.y))
        closest = closest_point2d_on_line2d(point, edge)
        return closest, closest.distance_to_point(point)


class _Outline(object):
    """The outline of a Polygon2D, which finds the vertices and edges near a point without looking at all of them.

    The outline is cut into slices across its longer direction, and each slice has a list of the edges in it. An
    edge is known by its first vertex, so a slice also has all the vertices in it.
    """

    def __init__(self, _polygon2D, _labels, _tolerance):
        # type: (Polygon2D, _VertexLabels, float) -> None
        self.labels = _labels
        self.tolerance = _tolerance
        # -- Ladybug compares the x and y of two vertices, so they can be a little further apart than the tolerance
        self.reach = _tolerance * 1.5 + _ROUNDING_MARGIN
        vertices = [_Vertex(v.x, v.y, _labels) for v in _polygon2D.vertices]
        for i, vertex in enumerate(vertices):
            vertices[i - 1].next = vertex
        self.first = vertices[0]
        self.update_slices()

    @property
    def vertices(self):
        # type: () -> List[_Vertex]
        """All the vertices, in order."""
        vertices = [self.first]
        while vertices[-1].next is not self.first:
            vertices.append(vertices[-1].next)
        return vertices

    # -------------------------------------------------------------------------
    # -- Finding the vertices and edges near a point

    def update_slices(self):
        # type: () -> None
        """Sort the edges into new slices. Needed once an edge is moved, or once many vertices are added."""
        vertices = self.vertices
        self.count = self.sliced_count = len(vertices)
        xs, ys = [v.x for v in vertices], [v.y for v in vertices]
        self.bounds = (min(xs), min(ys), max(xs), max(ys))
        x_min, y_min, x_max, y_max = self.bounds
        self.axis = 0 if x_max - x_min >= y_max - y_min else 1
        # -- One slice is quicker for a simple outline
        number = 1 if self.count <= _MAX_VERTICES_IN_ONE_SLICE else int(4 * math.sqrt(self.count))
        self.slices = [[] for _ in range(number)]  # type: List[List[_Vertex]]
        self.slice_width = max(x_max - x_min, y_max - y_min) / number or 1.0
        self.slices_start = self.bounds[self.axis]  # -- The bounds can change later
        for i, vertex in enumerate(vertices):
            vertex.position = i
            self.add_to_slices(vertex)
        # -- The vertices with no other part of the outline near them, except their own two edges. A vertex of
        # -- another polygon at the same place can only be snapped to this vertex, and adds no vertex.
        self.clear = dict((v.label, v) for v in vertices if self.is_clear(v))  # type: Dict[Tuple, _Vertex]

    def slice_range(self, _start, _end):
        # type: (float, float) -> range
        """Return the numbers of the slices from one distance along the outline to another."""
        low, last = self.slices_start, len(self.slices) - 1
        first_slice = int((_start - low) / self.slice_width)
        last_slice = int((_end - low) / self.slice_width)
        return range(max(0, min(first_slice, last)), max(0, min(last_slice, last)) + 1)

    def edge_slices(self, _vertex):
        # type: (_Vertex) -> range
        """Return the numbers of the slices with the edge which starts at a vertex."""
        a, b = (_vertex.x, _vertex.next.x) if self.axis == 0 else (_vertex.y, _vertex.next.y)
        return self.slice_range(min(a, b), max(a, b))

    def add_to_slices(self, _vertex):
        # type: (_Vertex) -> None
        for i in self.edge_slices(_vertex):
            self.slices[i].append(_vertex)

    def between(self, _bounds, _distance):
        # type: (Tuple[float, float, float, float], float) -> List[_Vertex]
        """Return each vertex whose edge might come within the distance of the bounds. Do not change the list."""
        if len(self.slices) == 1:
            return self.slices[0]
        numbers = self.slice_range(_bounds[self.axis] - _distance, _bounds[self.axis + 2] + _distance)
        if len(numbers) == 1:
            return self.slices[numbers[0]]
        found = {}  # type: Dict[_Vertex, None]
        for i in numbers:
            found.update(dict.fromkeys(self.slices[i]))
        return list(found)

    def near(self, _x, _y, _distance):
        # type: (float, float, float) -> List[_Vertex]
        """Return each vertex whose edge might come within the distance of a point. Do not change the list."""
        return self.between((_x, _y, _x, _y), _distance)

    def is_clear(self, _vertex):
        # type: (_Vertex) -> bool
        """Return True if no other part of the outline is near a vertex, except its own two edges."""
        distance = self.tolerance + self.reach
        x, y = _vertex.x, _vertex.y
        for other in self.near(x, y, distance):
            if other is _vertex:
                if other.next.distance_to(x, y) <= distance:
                    return False
            elif other.next is _vertex:
                if other.distance_to(x, y) <= distance:
                    return False
            elif other.edge_is_within(distance, x, y):
                return False
        return True

    # -------------------------------------------------------------------------
    # -- Adding vertices where another outline touches an edge

    def vertices_near(self, _other):
        # type: (_Outline) -> List[_Vertex]
        """Return the vertices near the bounds of another outline, without those it already has."""
        x_min, y_min, x_max, y_max = _other.bounds
        reach, clear = self.reach, _other.clear
        x_min, y_min, x_max, y_max = x_min - reach, y_min - reach, x_max + reach, y_max + reach
        return [
            v
            for v in self.between(_other.bounds, reach)
            if v.label not in clear and x_min <= v.x <= x_max and y_min <= v.y <= y_max
        ]

    def find_new_vertices(self, _vertices):
        # type: (List[_Vertex]) -> Dict[_Vertex, List[Point2D]]
        """Return the points which vertices of another outline add to each edge."""
        new = {}  # type: Dict[_Vertex, List[Point2D]]
        for v in _vertices:
            near = self.near(v.x, v.y, self.reach)
            edges = [e for e in near if e.edge_is_within(self.reach, v.x, v.y)]
            # -- Ladybug adds no vertex within the tolerance of one which is there already
            limit = self.tolerance * 0.999
            if not edges or any(e.distance_to(v.x, v.y) <= limit and e.label in self.clear for e in near):
                continue
            for edge in edges:
                point, distance = edge.closest_on_edge(v.x, v.y)
                if distance <= self.tolerance and all(
                    other.distance_to(point.x, point.y) > self.tolerance
                    for other in self.near(point.x, point.y, self.reach)
                ):
                    new.setdefault(edge, []).append(point)
        return new

    def add_vertices(self, _new_vertices):
        # type: (Dict[_Vertex, List[Point2D]]) -> None
        """Add the points found by find_new_vertices(), in order along each edge."""
        for edge, points in _new_vertices.items():
            points.sort(key=lambda p: edge.distance_to(p.x, p.y))

            old_slices, end, last = set(self.edge_slices(edge)), edge.next, edge
            added = []
            for point in points:
                vertex = _Vertex(point.x, point.y, self.labels)
                last.next, vertex.next, last = vertex, end, vertex
                added.append(vertex)
            for i in old_slices.difference(self.edge_slices(edge)):
                self.slices[i].remove(edge)
            for vertex in added:
                x_min, y_min, x_max, y_max = self.bounds
                x, y = vertex.x, vertex.y
                self.bounds = (min(x_min, x), min(y_min, y), max(x_max, x), max(y_max, y))
                self.add_to_slices(vertex)
            self.count += len(added)
            for vertex in added:
                self.update_clear(vertex)
        if self.count > 2 * self.sliced_count:
            self.update_slices()

    def update_clear(self, _vertex):
        # type: (_Vertex) -> None
        """Test the vertices near a new one again."""
        distance = self.tolerance + self.reach
        for v in self.near(_vertex.x, _vertex.y, distance):
            if v is _vertex or v.distance_to(_vertex.x, _vertex.y) <= distance * 1.01:
                if self.is_clear(v):
                    self.clear[v.label] = v
                elif self.clear.get(v.label) is v:
                    del self.clear[v.label]

    # -------------------------------------------------------------------------
    # -- Moving vertices onto another outline

    def snap_to(self, _other):
        # type: (_Outline) -> None
        """Move the same vertices to the same place as _other.polygon.snap_to_polygon(self.polygon)."""
        x_min, y_min, x_max, y_max = _other.bounds
        reach, clear = self.reach, _other.clear
        x_min, y_min, x_max, y_max = x_min - reach, y_min - reach, x_max + reach, y_max + reach
        moves = []  # type: List[Tuple[_Vertex, float, float]]
        for v in self.between(_other.bounds, reach):
            target = clear.get(v.label)
            if target is not None:
                if target.x != v.x or target.y != v.y:
                    moves.append((v, target.x, target.y))
            elif x_min <= v.x <= x_max and y_min <= v.y <= y_max:
                point = _other.snapped_point(v.x, v.y)
                if point is not None:
                    moves.append((v, point.x, point.y))
        for v, x, y in moves:
            self.move_vertex(v, x, y)

    def snapped_point(self, _x, _y):
        # type: (float, float) -> Point2D | None
        """Return the point of this outline to which Ladybug snaps a point, or None. A vertex goes before an edge."""
        near = self.near(_x, _y, self.reach)
        tolerance = self.tolerance
        vertices = [v for v in near if abs(_x - v.x) <= tolerance and abs(_y - v.y) <= tolerance]
        if vertices:
            first = min(vertices, key=lambda v: v.position)
            return Point2D(first.x, first.y)
        edges = [e for e in near if e.edge_is_within(self.reach, _x, _y)]
        for edge in sorted(edges, key=lambda e: e.position):
            point, distance = edge.closest_on_edge(_x, _y)
            if distance <= tolerance:
                return point
        return None

    def move_vertex(self, _vertex, _x, _y):
        # type: (_Vertex, float, float) -> None
        """Move a vertex. The edges need update_slices() before they are used again, but the vertices do not."""
        old_x, old_y = _vertex.x, _vertex.y
        _vertex.x, _vertex.y, _vertex.label = _x, _y, self.labels.get(_x, _y)
        x_min, y_min, x_max, y_max = self.bounds
        if old_x in (x_min, x_max) or old_y in (y_min, y_max):
            vertices = self.vertices
            xs, ys = [v.x for v in vertices], [v.y for v in vertices]
            self.bounds = (min(xs), min(ys), max(xs), max(ys))
        else:
            self.bounds = (min(x_min, _x), min(y_min, _y), max(x_max, _x), max(y_max, _y))
        distance = _x if self.axis == 0 else _y
        for i in self.slice_range(distance, distance):
            if _vertex not in self.slices[i]:
                self.slices[i].append(_vertex)


def _bounds_overlap(_bounds_1, _bounds_2, _tolerance):
    # type: (Tuple[float, float, float, float], Tuple[float, float, float, float], float) -> bool
    """Return the same as Polygon2D.overlapping_bounding_rect(), to the last digit."""
    for i in (0, 1):
        width_1, width_2 = _bounds_1[i + 2] - _bounds_1[i], _bounds_2[i + 2] - _bounds_2[i]
        center_1, center_2 = (_bounds_1[i] + _bounds_1[i + 2]) / 2, (_bounds_2[i] + _bounds_2[i + 2]) / 2
        if abs(center_1 - center_2) - (0.5 * width_1) - (0.5 * width_2) > _tolerance:
            return False
    return True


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
    for i, a in enumerate(outlines):
        for j in _later_neighbors(outlines, i):
            b = outlines[j]
            vertices_a, vertices_b = a.vertices_near(b), b.vertices_near(a)
            if vertices_a or vertices_b:
                new_a, new_b = a.find_new_vertices(vertices_b), b.find_new_vertices(vertices_a)
                if (new_a or new_b) and _bounds_overlap(a.bounds, b.bounds, _tolerance):
                    a.add_vertices(new_a)
                    b.add_vertices(new_b)
    for i, a in enumerate(outlines):
        a.update_slices()
        for j in _later_neighbors(outlines, i):
            outlines[j].snap_to(a)

    digits, base = rounding_tolerance(_tolerance / 100.0)
    return [
        boolean.BooleanPolygon(
            [[(base * round(v.x / base, digits), base * round(v.y / base, digits)) for v in o.vertices]]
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


class _EventList(getattr(boolean, "_LinkedList", object)):  # -- It is private, and this module must load without it
    """Ladybug's sorted list of the ends of segments, which finds the place of a new one sooner.

    Ladybug looks for each place from the start of the list. While the segments are loaded, this list looks from
    the last one added, since the next one is often close to it. The order of the list is the same.
    """

    def __init__(self, _tolerance):
        # type: (float) -> None
        boolean._LinkedList.__init__(self)
        self.root = self._LinkedList__root  # type: ignore
        self.last_added = self.root
        self.is_loading = True
        # -- Ladybug sorts by x, and by y if the x of two points differs by less than the tolerance
        self.margin = _tolerance * 100.0

    def getHead(self):
        # type: () -> boolean._Node
        self.is_loading = False  # -- The first ones are removed from now on, and new ones belong near the start
        return self.root.next

    def insertBefore(self, _node, _check):
        # type: (boolean._Node, Callable[[boolean._Node], bool]) -> None
        previous = self.root
        if self.is_loading:
            x, y = _node.pt.x, _node.pt.y
            previous = self.last_added
            while previous is not self.root and not (
                previous.pt.x < x - self.margin or (previous.pt.x == x and previous.pt.y < y - self.margin)
            ):
                previous = previous.previous
        following = previous.next
        while following is not None and not _check(following):
            previous, following = following, following.next
        previous.next, _node.previous, _node.next = _node, previous, following
        if following is not None:
            following.previous = _node
        self.last_added = _node


def _get_segments(_bool_polygon, _tolerance):
    # type: (boolean.BooleanPolygon, float) -> boolean._PolySegments
    """Return the same as boolean._segments()."""
    intersecter = boolean._RegionIntersecter(_tolerance)
    intersecter._Intersecter__eventRoot = _EventList(_tolerance)
    for region in _bool_polygon.regions:
        intersecter.addRegion(region)
    return boolean._PolySegments(intersecter.calculate(False), False)


def _join(_segments_1, _segments_2, _tolerance):
    # type: (boolean._PolySegments, boolean._PolySegments, float) -> boolean._PolySegments
    """Return the segments around the union of two sets of segments, as boolean._combine() finds them."""
    intersecter = boolean._SegmentIntersecter(_tolerance)
    intersecter._Intersecter__eventRoot = _EventList(_tolerance)
    segments = intersecter.calculate(_segments_1.segments, False, _segments_2.segments, False)
    return boolean._select_union(boolean._CombinedPolySegments(segments, False, False))


def _union_one_by_one(_bool_polygons, _tolerance):
    # type: (List[boolean.BooleanPolygon], float) -> boolean._PolySegments
    """Return the segments around the union of the polygons, found as boolean.union_all() does."""
    union = _get_segments(_bool_polygons[0], _tolerance)
    for polygon in _bool_polygons[1:]:
        union = _join(union, _get_segments(polygon, _tolerance), _tolerance)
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
    return _join(low, high, _tolerance)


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
        * List[Polygon2D]: Merged polygons in the first face's plane space. Empty if the faces cannot be merged:
            when the union fails, when their normals are not equal, or when no more than one of them is wider
            than the tolerance. The caller should then use the faces as they are.
    """

    reference_plane = _lbt_face3Ds[0].plane

    try:
        # ---------------------------------------------------------------------
        # -- Get all the LBT-Face3D Polygon2Ds in the same Plane-space
        translated_polygon2Ds = []  # type: List[Polygon2D]
        for polygon2D, plane in zip(get_lbt_Face3D_polygon2Ds(_lbt_face3Ds), get_lbt_Face3D_planes(_lbt_face3Ds)):
            translated_polygon2Ds.append(translate_polygon2D(polygon2D, plane, reference_plane, _tolerance))

        # ---------------------------------------------------------------------
        # -- Try and merge all the new Polygon2Ds together into a single one.
        return _boolean_union_all(translated_polygon2Ds, _tolerance)
    except Exception as e:
        # -- Do not return the polygons of the faces: one inside another would look like a hole in it.
        logger.debug("Cannot merge {} faces: {}".format(len(_lbt_face3Ds), e))
        return []
