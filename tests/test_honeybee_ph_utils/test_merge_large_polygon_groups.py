"""Large groups of polygons, and a check that the split union returns what Ladybug's own union returns."""

import random
import time
from math import cos, sin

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
@pytest.mark.parametrize("shape", ["gaps", "holes", "bricks"])
def test_split_union_matches_ladybug(shape, origin, seed):
    rand = random.Random(seed)
    points = {
        "gaps": lambda: _tiles(8, 5, lambda column, row: rand.random() < 0.2),
        "holes": lambda: _tiles(7, 5, _is_hole),
        "bricks": lambda: _bricks(6, 7),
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


@pytest.mark.parametrize(
    "points, outlines",
    [(_tiles(1000, 1), 1), (_tiles(1, 1000), 1), (_tiles(34, 34, _is_hole), 65)],
    ids=["strip-x", "strip-y", "grid-with-holes"],
)
def test_merge_2000_triangles_in_seconds(points, outlines, caplog):
    assert len(points) >= 2000

    start = time.time()
    merged = polygon2d_tools.merge_lbt_face_polygons(_faces(points), TOLERANCE)

    # -- About 2 seconds on a laptop. Ladybug's own union needs more than 20 minutes for a strip.
    assert time.time() - start < 30
    assert len(merged) == outlines
    assert _net_area(merged) == pytest.approx(len(points) / 2, abs=0.01)
    assert not caplog.records  # -- Not the fallback


def test_uses_ladybug_if_the_split_union_fails(monkeypatch, caplog):
    faces = _faces(_tiles(5, 4))
    expected = polygon2d_tools.merge_lbt_face_polygons(faces, TOLERANCE)

    def _fail(*args):
        raise AttributeError("not in this version of Ladybug")

    monkeypatch.setattr(polygon2d_tools, "_union_segments", _fail)
    merged = polygon2d_tools.merge_lbt_face_polygons(faces, TOLERANCE)

    assert [p.vertices for p in merged] == [p.vertices for p in expected]
    assert "not in this version of Ladybug" in caplog.text


def test_polygons_narrower_than_the_tolerance_are_left_out():
    sliver = [(0, 0), (5, 0), (5, TOLERANCE / 10)]
    assert polygon2d_tools.merge_lbt_face_polygons(_faces([sliver, sliver]), TOLERANCE) == []

    merged = polygon2d_tools.merge_lbt_face_polygons(_faces([sliver] + _tiles(5, 4)), TOLERANCE)
    assert [p.area for p in merged] == pytest.approx([20])
