"""Large groups of polygons, and a check that the split union returns what Ladybug's own union returns."""

import random
import time
from math import cos, pi, sin

import pytest
from ladybug_geometry.geometry2d.pointvector import Point2D
from ladybug_geometry.geometry2d.polygon import Polygon2D
from ladybug_geometry.geometry3d import Face3D, Point3D

from honeybee_ph_utils import polygon2d_tools

TOLERANCE = 0.001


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


def _fan(_count, _radius=1000):
    """Triangles which all share the center of a circle."""
    rim = [(_radius * cos(2 * pi * i / _count), _radius * sin(2 * pi * i / _count)) for i in range(_count)]
    return [[(0, 0), rim[i - 1], rim[i]] for i in range(_count)]


def _is_hole(_column, _row):
    return _column % 4 == 2 and _row % 4 == 2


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


def test_outline_is_kept_if_joining_the_halves_leaves_a_gap():
    """Rows about as thin as the tolerance, where Ladybug's union depends on the order of the polygons."""
    points = [
        [(x, y), (x + 1, y), (x + 1, y + 0.005), (x, y + 0.005)]
        for y, offset in [(0, 0.0015), (0.005, 0.0012), (0.01, 0.0019), (0.015, 0.00101)]
        for x in [column + offset for column in range(5)]
    ]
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
        (_fan(2000), 1, 1000 * 1000**2 * sin(2 * pi / 2000)),
    ],
    ids=["strip-x", "strip-y", "grid-with-holes", "fan"],
)
def test_merge_2000_triangles_in_seconds(points, outlines, area, caplog):
    assert len(points) >= 2000

    start = time.time()
    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(points), TOLERANCE)

    # -- About 2 to 4 seconds on a laptop. Ladybug's own union needs more than 20 minutes for a strip.
    assert time.time() - start < 30
    assert len(merged) == outlines
    assert _net_area(merged) == pytest.approx(area, rel=1e-5)
    assert not caplog.records  # -- Not the fallback


@pytest.mark.parametrize("missing", ["ladybug_geometry.util.rounding_tolerance", "ladybug_geometry.boolean._combine"])
def test_uses_ladybug_if_a_function_is_missing(missing, monkeypatch, caplog):
    """Older versions of Ladybug have no rounding_tolerance(), and the other functions are private to it."""
    polygons = _placed(_tiles(5, 4), random.Random(0), (0, 0))
    expected = Polygon2D.boolean_union_all(polygons, TOLERANCE)

    monkeypatch.delattr(missing)
    monkeypatch.setattr(Polygon2D, "boolean_union_all", lambda *args: expected)

    assert polygon2d_tools._boolean_union_all(polygons, TOLERANCE) is expected
    assert missing.split(".")[-1] in caplog.text


def test_polygons_narrower_than_the_tolerance_are_left_out():
    sliver = [(0, 0), (5, 0), (5, TOLERANCE / 10)]
    assert polygon2d_tools.merge_lbt_face_polygons(_faces([sliver, sliver]), TOLERANCE) == []

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces([sliver] + _tiles(5, 4)), TOLERANCE)
    assert [p.area for p in merged] == pytest.approx([20])
