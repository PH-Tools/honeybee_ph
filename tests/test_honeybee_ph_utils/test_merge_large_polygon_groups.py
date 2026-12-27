"""Large groups of polygons, and a check that the split union returns what Ladybug's own union returns."""

import importlib.util
import random
import time
from math import cos, pi, sin

import pytest
from ladybug_geometry import boolean
from ladybug_geometry.geometry2d.pointvector import Point2D
from ladybug_geometry.geometry2d.polygon import Polygon2D
from ladybug_geometry.geometry3d import Face3D, Point3D

from honeybee_ph_utils import polygon2d_tools

TOLERANCE = 0.001


@pytest.fixture(autouse=True)
def _split_small_groups_too(monkeypatch):
    """Small groups normally go to Ladybug. Here they do not, so that they test the split union."""
    monkeypatch.setattr(polygon2d_tools, "_MAX_POLYGONS_FOR_LADYBUG", 0)


def _tiles(_columns, _rows, _is_gap=lambda column, row: False):
    """Two triangles for each cell of a grid."""
    return [
        triangle
        for x in range(_columns)
        for y in range(_rows)
        if not _is_gap(x, y)
        for triangle in ([(x, y), (x + 1, y), (x + 1, y + 1)], [(x, y), (x + 1, y + 1), (x, y + 1)])
    ]


def _bricks(_columns, _rows):
    """Rows of rectangles, each row shifted, so that corners meet the middle of an edge."""
    return [
        [(x, y), (x + 2, y), (x + 2, y + 1), (x, y + 1)]
        for y in range(_rows)
        for x in [column * 2 + (y % 3) * 0.7 for column in range(_columns)]
    ]


def _fan(_count, _gap=0.0):
    """Triangles which all share the center of a circle. The centers of its two halves can have a gap."""
    rim = [(1000 * cos(2 * pi * i / _count), 1000 * sin(2 * pi * i / _count)) for i in range(_count + 1)]
    return [[(0 if i < _count / 2 else _gap, 0), rim[i], rim[i + 1]] for i in range(_count)]


def _long_edge(_count, _height=0.0):
    """A row of triangles which all touch one long polygon. With a height, its edge goes up and down."""
    edge = [(i, (i % 2) * _height) for i in range(_count + 1)]
    large = edge + [(_count, 5), (0, 5)] if _height else [(0, 0), (_count, 0), (_count / 2, 5)]
    return [large] + [[edge[i], (i + 0.5, -1), edge[i + 1]] for i in range(_count)]


def _is_hole(_column, _row):
    return _column % 4 == 2 and _row % 4 == 2


def _rectangles(_corners, _height):
    return [[(x, y), (x + 1, y), (x + 1, y + _height), (x, y + _height)] for x, y in _corners]


def _placed(_points, _random, _origin):
    """Turn the shapes, move them, shift each vertex by less than the tolerance, and mix up their order."""
    angle = _random.uniform(0, 6)
    shift = lambda: _random.uniform(-0.3, 0.3) * TOLERANCE
    polygons = [
        Polygon2D(
            [
                Point2D(
                    _origin[0] + x * cos(angle) - y * sin(angle) + shift(),
                    _origin[1] + x * sin(angle) + y * cos(angle) + shift(),
                )
                for x, y in points
            ]
        )
        for points in _points
    ]
    _random.shuffle(polygons)
    return polygons


def _faces(_points):
    return [Face3D([Point3D(x, y, 3) for x, y in points]) for points in _points]


def _ladybug_union_segments(_polygons, _tolerance):
    """The segments of boolean.union_all(), before they are joined to outlines."""
    union = boolean._segments(_polygons[0], _tolerance)
    for polygon in _polygons[1:]:
        union = boolean._select_union(boolean._combine(union, boolean._segments(polygon, _tolerance), _tolerance))
    return union


def _net_area(_polygons):
    """The area of the largest outline, less the holes in it."""
    areas = sorted(p.area for p in _polygons)
    return areas[-1] - sum(areas[:-1])


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("origin", [(0, 0), (5000, -20000)])
@pytest.mark.parametrize("shape", ["gaps", "holes", "bricks", "fan"])
def test_split_union_matches_ladybug(shape, origin, seed):
    rand = random.Random(seed)
    points = {
        "gaps": lambda: _tiles(8, 5, lambda column, row: rand.random() < 0.2),
        "holes": lambda: _tiles(7, 5, _is_hole),
        "bricks": lambda: _bricks(6, 7),
        "fan": lambda: _fan(40),
    }[shape]()
    polygons = _placed(points, rand, origin)
    assert len(polygons) > 2 * polygon2d_tools._MAX_POLYGONS_PER_UNION

    expected = Polygon2D.boolean_union_all(polygons, TOLERANCE)
    assert [p.vertices for p in polygon2d_tools._boolean_union_all(polygons, TOLERANCE)] == [
        p.vertices for p in expected
    ]


def test_split_union_of_overlapping_polygons_covers_the_same_area():
    rand = random.Random(1)
    corners = [(rand.uniform(0, 8), rand.uniform(0, 8)) for _ in range(40)]
    polygons = _placed([[(x, y), (x + 2, y), (x + 2, y + 2), (x, y + 2)] for x, y in corners], rand, (0, 0))

    expected = Polygon2D.boolean_union_all(polygons, TOLERANCE)
    result = polygon2d_tools._boolean_union_all(polygons, TOLERANCE)
    assert sorted(p.area for p in result) == pytest.approx(sorted(p.area for p in expected), abs=TOLERANCE)


@pytest.mark.parametrize("seed", range(12))
def test_clean_up_matches_ladybug_for_distances_equal_to_the_tolerance(seed):
    """Here the last digit of a coordinate decides whether Ladybug snaps a vertex."""
    rand = random.Random(seed)
    corners = [
        (column + rand.randint(0, 4) * TOLERANCE / 2, row * 0.01 + rand.randint(0, 2) * TOLERANCE / 2)
        for column in range(4)
        for row in range(4)
    ]
    rand.shuffle(corners)
    polygons = [Polygon2D([Point2D(*p).rotate(seed, Point2D()) for p in r]) for r in _rectangles(corners, 0.01)]

    expected = Polygon2D.preprocess_polygons_for_boolean(polygons, TOLERANCE)
    result = polygon2d_tools._preprocess_polygons(polygons, TOLERANCE)
    assert [[(p.x, p.y) for p in b.regions[0]] for b in result] == [
        [(p.x, p.y) for p in b.regions[0]] for b in expected
    ]


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("height", [0, 2 * TOLERANCE, 0.3])
@pytest.mark.parametrize("max_vertices", [8, 0])
def test_clean_up_matches_ladybug_for_a_long_edge(max_vertices, height, seed, monkeypatch):
    monkeypatch.setattr(polygon2d_tools, "_MAX_VERTICES_IN_ONE_SLICE", max_vertices)
    rand = random.Random(seed)
    shift = lambda: rand.choice([0, 0, 0, 0, 0.5, 1, -1, 1.4]) * TOLERANCE
    points = [[(x + shift(), y + shift()) for x, y in p] for p in _long_edge(25, height)]
    polygons = _placed(points, rand, (0, 0)) if seed % 2 else [Polygon2D([Point2D(*v) for v in p]) for p in points]

    expected = Polygon2D.preprocess_polygons_for_boolean(polygons, TOLERANCE)
    result = polygon2d_tools._preprocess_polygons(polygons, TOLERANCE)
    assert max(len(b.regions[0]) for b in result) > 20
    assert [[(p.x, p.y) for p in b.regions[0]] for b in result] == [
        [(p.x, p.y) for p in b.regions[0]] for b in expected
    ]


@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("height", [0.003, 1])
def test_union_one_by_one_matches_ladybug(height, seed):
    """Ladybug's result depends on the order of its list of segments for faces as thin as this."""
    rand = random.Random(seed)
    corners = [
        (column + rand.randint(0, 4) * TOLERANCE / 2, row * height + rand.randint(0, 2) * TOLERANCE / 2)
        for column in range(4)
        for row in range(3)
    ]
    rand.shuffle(corners)
    turned = [[(y, x) for x, y in r] for r in _rectangles(corners, height)]
    polygons = polygon2d_tools._preprocess_polygons(
        [Polygon2D([Point2D(*v) for v in r]) for r in (turned if seed % 2 else _rectangles(corners, height))],
        TOLERANCE,
    )

    def _segments_or_error(_union):
        try:
            return [str(s) for s in _union(polygons, TOLERANCE / 1000).segments]
        except Exception as e:
            return str(e)  # -- Ladybug cannot join some of these

    assert _segments_or_error(polygon2d_tools._union_one_by_one) == _segments_or_error(_ladybug_union_segments)


def test_clean_up_matches_ladybug_for_a_gap_equal_to_the_tolerance():
    """Ladybug finds the gap between these bounds to be a little more than the tolerance, and adds no vertex."""
    end = 1.2 + 1.56  # -- Not quite 2.76, which matters here
    corners = [(1.2, 0, end, 2), (end + TOLERANCE, 0.5, end + TOLERANCE + 0.53, 1.5)]
    polygons = [Polygon2D([Point2D(*v) for v in [(a, b), (c, b), (c, d), (a, d)]]) for a, b, c, d in corners]

    expected = Polygon2D.preprocess_polygons_for_boolean(polygons, TOLERANCE)
    result = polygon2d_tools._preprocess_polygons(polygons, TOLERANCE)
    assert [[(p.x, p.y) for p in b.regions[0]] for b in result] == [
        [(p.x, p.y) for p in b.regions[0]] for b in expected
    ]


def test_clean_up_sees_a_vertex_two_tolerances_from_the_other_polygon(monkeypatch):
    """A notch ends just above the lower edge, so Ladybug adds no vertex to the edge there."""
    monkeypatch.setattr(polygon2d_tools, "_MAX_VERTICES_IN_ONE_SLICE", 0)
    points = [
        [(0, 0), (10, 0), (10, 5), (6, 5), (5, 0.95 * TOLERANCE), (4, 5), (0, 5)],
        [(5, -0.9 * TOLERANCE), (4, -2), (6, -2)],
    ]
    polygons = [Polygon2D([Point2D(*v) for v in p]) for p in points]

    expected = Polygon2D.preprocess_polygons_for_boolean(polygons, TOLERANCE)
    result = polygon2d_tools._preprocess_polygons(polygons, TOLERANCE)
    assert [[(p.x, p.y) for p in b.regions[0]] for b in result] == [
        [(p.x, p.y) for p in b.regions[0]] for b in expected
    ]


def test_clean_up_matches_ladybug_for_vertices_at_the_same_distance_along_an_edge():
    """Two vertices are added to the first edge of the triangle. Ladybug's order for them depends on the outline."""
    points = [
        [(0, 0), (10, 1), (0, 1)],
        [(0.011685, 0.0020775), (0.011865, 0.0002775), (4, -1), (4, 2)],
    ]
    polygons = [Polygon2D([Point2D(*v) for v in p]) for p in points]

    expected = Polygon2D.preprocess_polygons_for_boolean(polygons, TOLERANCE)
    result = polygon2d_tools._preprocess_polygons(polygons, TOLERANCE)
    assert [[(p.x, p.y) for p in b.regions[0]] for b in result] == [
        [(p.x, p.y) for p in b.regions[0]] for b in expected
    ]


def test_no_outline_is_lost_where_edges_cross_at_nearly_the_same_x():
    """Ladybug sorts points by y if their x is nearly equal, so its list is not strictly sorted by x here."""

    def _rectangle(x1, y1, x2, y2):
        return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]

    points = []
    for y, k in [(0, 0.15), (10, 0.075)]:
        points.append(_rectangle(-1, y, 1, y + 0.3))
        points.append([(0, y - k), (0.00001, y + 1 - k), (-2, y + 1 - k), (-2, y - k)])
    points += [_rectangle(0, 20, 1, 21), _rectangle(-1, 30, 0, 31)]
    points += [_rectangle(100 + i, 0, 101 + i, 1) for i in range(95)]
    polygons = [Polygon2D([Point2D(*v) for v in p]) for p in points]

    expected = Polygon2D.boolean_union_all(polygons, TOLERANCE)
    result = polygon2d_tools._boolean_union_all(polygons, TOLERANCE)
    assert len(result) == 5
    assert sorted(p.area for p in result) == pytest.approx(sorted(p.area for p in expected))


def test_union_one_by_one_matches_ladybug_for_a_long_chain_of_nearly_equal_x():
    """Two outlines cross 150 times. The x of each crossing is less than the tolerance from the next one."""
    first, second = [(-20, -5)], [(-21, -6)]
    for i in range(150):
        length = 1 + (150 - i) * 0.001
        y, x = 3.2 * i, -11 * length + (150 - i) * 0.00001
        rising, falling = [(x, y - 1.1), (length, y + 0.1)], [(length, y - 0.1), (x, y + 1.1)]
        first += falling if i % 2 else rising
        second += rising if i % 2 else falling
    points = [
        first + [(-20, 485)],
        second + [(-21, 486)],
        [(0.00011, 150), (1, 150), (1, 151), (0.00011, 151)],
    ]
    polygons = Polygon2D.preprocess_polygons_for_boolean(
        [Polygon2D([Point2D(*v) for v in p]) for p in points], TOLERANCE
    )

    expected = _ladybug_union_segments(polygons, TOLERANCE / 1000)
    result = polygon2d_tools._union_one_by_one(polygons, TOLERANCE / 1000)
    assert [str(s) for s in result.segments] == [str(s) for s in expected.segments]


def test_faces_shifted_by_the_tolerance_are_merged():
    corners = [(4.0015, 0), (3.0008, 0.02), (4.0005, 0.01), (3.0005, 0.01), (3.0015, 0)]
    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(_rectangles(corners, 0.01)), TOLERANCE)
    assert [p.area for p in merged] == pytest.approx([0.0500035])


def test_two_vertices_of_one_face_at_the_same_place_are_both_snapped():
    """The two differ by a rounding error, but are rounded to different coordinates if they are not snapped."""
    a, b = -0.5000050001, -0.5000049999
    points = [
        [(1, 0), (0, a), (0, -1), (1, -1)],
        [(0, b), (-1, 0), (-1, -1), (0, -1), (0, a), (-0.5, -0.7), (-0.5, -0.3)],
    ]
    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(points), TOLERANCE)
    assert sorted(p.area for p in merged) == pytest.approx([0.1, 1.5], abs=1e-4)


def test_outline_is_kept_if_joining_the_halves_leaves_a_gap():
    """Rows about as thin as the tolerance, where Ladybug's union depends on the order of the polygons."""
    rows = [(0, 0.0015), (0.005, 0.0012), (0.01, 0.0019), (0.015, 0.00101)]
    points = _rectangles([(column + offset, y) for y, offset in rows for column in range(5)], 0.005)
    points.pop(7)  # -- Leaves a hole
    random.Random(21).shuffle(points)

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(points), TOLERANCE)
    assert sorted(p.area for p in merged) == pytest.approx([0.005, 0.1], abs=1e-5)


@pytest.mark.parametrize(
    "points, outlines, area",
    [
        (_tiles(1000, 1), 1, 1000),
        (_tiles(1, 1000), 1, 1000),
        (_tiles(34, 34, _is_hole), 65, 1092),
    ],
    ids=["strip-x", "strip-y", "grid-with-holes"],
)
def test_merge_2000_triangles_in_seconds(points, outlines, area, caplog):
    assert len(points) >= 2000

    start = time.time()
    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(points), TOLERANCE)

    # -- About 2 seconds on a laptop. Ladybug's own union needs more than 20 minutes for a strip.
    assert time.time() - start < 30
    assert len(merged) == outlines
    assert _net_area(merged) == pytest.approx(area, rel=1e-5)
    assert not caplog.records  # -- Not the fallback


@pytest.mark.parametrize("gap", [0, TOLERANCE * 0.1, TOLERANCE * 0.95])
def test_only_the_triangles_of_a_fan_which_matter_are_compared(gap, monkeypatch, caplog):
    """The bounds of all the triangles overlap at the center, so 200 of them make 19,900 pairs."""
    calls = []
    for name in ("intersect_segments", "snap_to_polygon"):
        original = getattr(Polygon2D, name)
        monkeypatch.setattr(Polygon2D, name, lambda *args, _original=original: calls.append(1) or _original(*args))

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(_fan(200, gap)), TOLERANCE)

    assert len(calls) <= 400
    assert [p.area for p in merged] == pytest.approx([200 / 2 * 1000**2 * sin(2 * pi / 200)], rel=1e-5)
    assert not caplog.records  # -- Not the fallback


@pytest.mark.parametrize("height", [0, 0.3])
def test_long_edge_with_many_faces_is_merged_in_seconds(height, caplog):
    points = _long_edge(600, height)
    faces = _faces(points)

    start = time.time()
    merged = polygon2d_tools.merge_lbt_face_polygons(faces, TOLERANCE)

    # -- Less than a second on a laptop. It was more than a minute when the whole edge was compared each time.
    assert time.time() - start < 20
    assert [p.area for p in merged] == pytest.approx([sum(f.area for f in faces)])
    assert not caplog.records


def test_small_groups_go_straight_to_ladybug(monkeypatch):
    monkeypatch.undo()
    monkeypatch.setattr(polygon2d_tools, "_preprocess_polygons", lambda *args: pytest.fail("not Ladybug's own union"))

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(_tiles(10, 5)), TOLERANCE)
    assert [p.area for p in merged] == pytest.approx([50])


@pytest.mark.parametrize(
    "missing", ["ladybug_geometry.util.rounding_tolerance", "ladybug_geometry.boolean._SegmentIntersecter"]
)
def test_uses_ladybug_if_a_function_is_missing(missing, monkeypatch, caplog):
    """Older versions of Ladybug have no rounding_tolerance(), and the other functions are private to it."""
    polygons = _placed(_tiles(5, 4), random.Random(0), (0, 0))
    expected = Polygon2D.boolean_union_all(polygons, TOLERANCE)

    monkeypatch.delattr(missing)
    monkeypatch.setattr(Polygon2D, "boolean_union_all", lambda *args: expected)

    assert polygon2d_tools._boolean_union_all(polygons, TOLERANCE) is expected
    assert missing.split(".")[-1] in caplog.text


def test_module_loads_without_the_private_classes_of_ladybug(monkeypatch):
    monkeypatch.delattr(boolean, "_LinkedList")
    spec = importlib.util.spec_from_file_location("polygon2d_tools_copy", polygon2d_tools.__file__)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    monkeypatch.setattr(Polygon2D, "boolean_union_all", lambda *args: ["Ladybug's own union"])
    polygons = [Polygon2D([Point2D(*v) for v in p]) for p in _tiles(20, 4)]
    assert module._boolean_union_all(polygons, TOLERANCE) == ["Ladybug's own union"]


def test_polygons_narrower_than_the_tolerance_are_left_out():
    sliver = [(0, 0), (5, 0), (5, TOLERANCE / 10)]
    assert polygon2d_tools.merge_lbt_face_polygons(_faces([sliver, sliver]), TOLERANCE) == []

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces([sliver] + _tiles(5, 4)), TOLERANCE)
    assert [p.area for p in merged] == pytest.approx([20])
