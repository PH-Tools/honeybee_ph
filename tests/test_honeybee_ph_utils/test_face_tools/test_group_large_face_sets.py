"""Large groups of faces, and a check that the indexed searches return what a plain search returns."""

import random
from itertools import combinations
from math import radians

import pytest
from honeybee.shade import Shade
from ladybug_geometry.geometry3d import Face3D, Plane, Point3D, Vector3D

from honeybee_ph_utils import face_tools

TOLERANCE = 0.001
ANGLE_TOLERANCE = radians(1.0)


def _shade(_name, _points):
    return Shade("shade_{}".format(_name), Face3D([Point3D(*p) for p in _points]))


def _names(_groups):
    return [[f.identifier for f in group] for group in _groups]


def _plain_sort_by_co_planar(_faces):
    """Compare each face with the first face of every group."""
    groups = []
    for f in _faces:
        for group in groups:
            if f.geometry.plane.is_coplanar_tolerance(group[0].geometry.plane, TOLERANCE, ANGLE_TOLERANCE):
                group.append(f)
                break
        else:
            groups.append([f])
    return groups


def _plain_find_connected(_faces):
    """Test every pair of faces, and join the groups of the two if they touch."""
    groups = [[f] for f in _faces]
    for a, b in combinations(_faces, 2):
        if face_tools.hb_faces_are_touching(a, b, TOLERANCE):
            group_a, group_b = [next(g for g in groups if f in g) for f in (a, b)]
            if group_a is not group_b:
                groups.remove(group_b)
                group_a.extend(group_b)
    order = [f.identifier for f in _faces]
    groups = [sorted(g, key=lambda f: order.index(f.identifier)) for g in groups]
    return sorted(groups, key=lambda g: order.index(g[0].identifier))


def _random_co_planar_candidates(_random, _origin):
    """Shades on a few planes, shifted and tilted by about the tolerances, some of them facing the other way."""
    normals = [Vector3D(*[_random.uniform(-1, 1) for _ in range(3)]) for _ in range(4)]
    shades = []
    for i in range(150):
        n = _random.choice(normals).normalize()
        o = _origin + n * (_random.choice([0, 1, 2]) + _random.uniform(-1, 1) * TOLERANCE)
        tilt = Vector3D(*[_random.uniform(-1, 1) * ANGLE_TOLERANCE * _random.choice([0, 0.001, 1]) for _ in range(3)])
        plane = Plane((n + tilt) * _random.choice([1, -1]), o)
        # -- Start each shade at another point of its plane, since the test measures from the plane's origin
        start = plane.xy_to_xyz(plane.xyz_to_xy(o).move(plane.xyz_to_xy(o + plane.x * _random.uniform(0, 5))))
        plane = Plane(plane.n, start, plane.x)
        shades.append(Shade("shade_{}".format(i), Face3D.from_rectangle(1, 1, plane)))
    return shades


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("origin", [Point3D(0, 0, 0), Point3D(5000, -20000, 300)])
def test_co_planar_groups_match_a_plain_search(seed, origin):
    shades = _random_co_planar_candidates(random.Random(seed), origin)
    expected = _plain_sort_by_co_planar(shades)

    assert 1 < len(expected) < len(shades)
    assert _names(face_tools.sort_hb_faces_by_co_planar(shades, TOLERANCE, ANGLE_TOLERANCE)) == _names(expected)


def test_face_which_matches_two_groups_joins_the_earlier_one():
    def flat(_name, _z):
        return _shade(_name, [(0, 0, _z), (1, 0, _z), (1, 1, _z), (0, 1, _z)])

    # -- 'middle' is within tolerance of both others, which are not within tolerance of each other
    low, high, middle = flat("low", 0.0), flat("high", 0.0015), flat("middle", 0.00075)

    assert _names(face_tools.sort_hb_faces_by_co_planar([low, high, middle], TOLERANCE, ANGLE_TOLERANCE)) == [
        ["shade_low", "shade_middle"],
        ["shade_high"],
    ]
    assert _names(face_tools.sort_hb_faces_by_co_planar([high, low, middle], TOLERANCE, ANGLE_TOLERANCE)) == [
        ["shade_high", "shade_middle"],
        ["shade_low"],
    ]


def _random_rectangles(_random):
    """Rectangles of mixed sizes, some of them not quite planar, and some long ones which cross others."""
    shades = []
    for i in range(120):
        x, y = _random.randrange(40), _random.randrange(40)
        w, d = _random.choice([(12, 9), (15, 0.5), (0.5, 15)] if i % 20 == 0 else [(1, 1), (2, 1), (1, 3)])
        z = _random.choice([0, 0, 0.0005, 0.2])
        shades.append(_shade(i, [(x, y, 0), (x + w, y, 0), (x + w, y + d, z), (x, y + d, 0)]))
    return shades


@pytest.mark.parametrize("seed", range(12))
def test_connected_groups_match_a_plain_search(seed):
    shades = _random_rectangles(random.Random(seed))
    expected = _plain_find_connected(shades)

    assert 1 < len(expected) < len(shades)
    assert _names(face_tools.find_connected_HB_Faces(shades, TOLERANCE)) == _names(expected)


@pytest.mark.parametrize("seed", range(12))
def test_connected_groups_do_not_depend_on_the_order_of_the_faces(seed):
    rand = random.Random(seed)
    shades = _random_rectangles(rand)
    groups = face_tools.find_connected_HB_Faces(shades, TOLERANCE)
    rand.shuffle(shades)
    shuffled_groups = face_tools.find_connected_HB_Faces(shades, TOLERANCE)

    assert {frozenset(g) for g in _names(shuffled_groups)} == {frozenset(g) for g in _names(groups)}


def test_group_several_thousand_touching_faces():
    """A flat strip of triangles, each touching the next, is one group."""
    shades = []
    for i in range(2_000):
        shades.append(_shade("{}_a".format(i), [(i, 0, 0), (i + 1, 0, 0), (i, 1, 0)]))
        shades.append(_shade("{}_b".format(i), [(i + 1, 0, 0), (i + 1, 1, 0), (i, 1, 0)]))

    groups = face_tools.group_hb_faces(shades, TOLERANCE, 1.0)

    assert [len(group) for group in groups] == [4_000]


def test_co_planar_sort_tests_few_pairs_of_parallel_faces(monkeypatch):
    """Parallel faces at different heights, such as louvers, are not all tested against each other."""
    shades = [_shade(i, [(0, 0, i * 0.1), (1, 0, i * 0.1), (1, 1, i * 0.1)]) for i in range(1_000)]
    calls = []
    is_coplanar_tolerance = Plane.is_coplanar_tolerance
    monkeypatch.setattr(Plane, "is_coplanar_tolerance", lambda *args: calls.append(1) or is_coplanar_tolerance(*args))

    assert len(face_tools.sort_hb_faces_by_co_planar(shades, TOLERANCE, ANGLE_TOLERANCE)) == 1_000
    assert len(calls) < 1_000


def test_connected_groups_keep_the_neighbor_of_a_warped_face_with_a_hole():
    """Ladybug moves the vertices of a face with holes onto its plane, so they can lie outside its min and max."""
    # -- The plane is z = -x. The boundary is up to 1.2 mm off it, the hole is on it.
    boundary = [(0.0011, 0, 0), (1.0011, 0, -0.9988), (1.0011, 1, -1), (0.0011, 1, 0.0012)]
    hole = [(0.25, 0.25, -0.25), (0.75, 0.25, -0.75), (0.75, 0.75, -0.75), (0.25, 0.75, -0.25)]
    plane = Plane(Vector3D(1, 0, 1), Point3D(0, 0, 0))
    warped = Shade("shade_warped", Face3D([Point3D(*p) for p in boundary], plane, holes=[[Point3D(*p) for p in hole]]))
    x = min(v.x for v in warped.vertices)
    corner = next(v for v in warped.vertices if v.x == x)
    # -- 0.8 mm from the moved vertex, and further than the tolerance outside the face's own min
    neighbor = _shade("neighbor", [(x - 0.0008, corner.y, corner.z), (-1, corner.y, 1), (-1, corner.y + 1, 1)])

    assert neighbor.geometry.max.x < warped.geometry.min.x - TOLERANCE
    assert _names(_plain_find_connected([warped, neighbor])) == [["shade_warped", "shade_neighbor"]]
    assert _names(face_tools.find_connected_HB_Faces([warped, neighbor], TOLERANCE)) == [
        ["shade_warped", "shade_neighbor"]
    ]
