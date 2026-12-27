import math
import random

import pytest
from honeybee.face import Face
from honeybee.shade import Shade
from ladybug_geometry.geometry3d import Face3D, Point3D, Vector3D

from honeybee_ph_utils import face_tools


def test_are_touching_true():
    # Define two touching faces
    face1 = Face.from_vertices("face_1", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
    face2 = Face.from_vertices("face_2", [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)])

    # Check that the faces are touching
    assert face_tools.hb_faces_are_touching(face1, face2, 0.01) == True


def test_are_touching_false():
    # Define two non-touching faces
    face1 = Face.from_vertices("f1", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
    face2 = Face.from_vertices("f2", [(0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1)])

    # Check that the faces are not touching
    assert face_tools.hb_faces_are_touching(face1, face2, 0.01) == False


def test_are_touching_in_both_directions_if_only_one_has_a_vertex_on_the_other():
    large = Face.from_vertices("large", [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0)])
    small = Face.from_vertices("small", [(9.5, 4, 0), (10.5, 4, 0), (10.5, 5, 0), (9.5, 5, 0)])

    assert face_tools.hb_faces_are_touching(large, small, 0.01)
    assert face_tools.hb_faces_are_touching(small, large, 0.01)


def _rectangle(_x, _y, _width, _depth, _start=0, _hole=None):
    """A flat Shade, with its vertices starting from any of its corners."""

    def corners(x, y, width, depth):
        return [Point3D(x, y), Point3D(x + width, y), Point3D(x + width, y + depth), Point3D(x, y + depth)]

    boundary = corners(_x, _y, _width, _depth)
    return Shade("shade", Face3D(boundary[_start:] + boundary[:_start], holes=[corners(*_hole)] if _hole else None))


def _touching(_shade_1, _shade_2):
    """The answer has to be the same in both directions."""
    answers = {
        face_tools.hb_faces_are_touching(_shade_1, _shade_2, 0.001),
        face_tools.hb_faces_are_touching(_shade_2, _shade_1, 0.001),
    }
    assert len(answers) == 1
    return answers.pop()


@pytest.mark.parametrize("start", range(4))
@pytest.mark.parametrize("gap, expected", [(0, True), (0.0005, True), (0.001, True), (0.00101, False)])
@pytest.mark.parametrize("side", ["left", "right", "bottom", "top"])
def test_faces_which_meet_along_part_of_an_edge(side, gap, expected, start):
    large = _rectangle(0, 0, 10, 10, start)
    x, y = {"left": (-1 - gap, 4), "right": (10 + gap, 4), "bottom": (4, -1 - gap), "top": (4, 10 + gap)}[side]

    assert _touching(large, _rectangle(x, y, 1, 1)) == expected


@pytest.mark.parametrize("height, expected", [(0, True), (0.001, True), (0.00101, False)])
def test_faces_which_cross_are_touching(height, expected):
    crossing = _rectangle(4, 0, 1, 10).geometry.move(Vector3D(0, 0, height))

    assert _touching(_rectangle(0, 4, 10, 1), Shade("crossing", crossing)) == expected


@pytest.mark.parametrize("flip", [False, True])
def test_faces_exactly_the_tolerance_apart_are_touching(flip):
    # -- Without an allowance for rounding, the answer depends on the direction of the edges
    points = [Point3D(*p) for p in [(0, 0), (4, -3), (25, 25), (21, 28)]]
    face = Shade("face", Face3D(points[::-1] if flip else points))
    triangle = Shade("triangle", Face3D([Point3D(*p) for p in [(5.125, 7.875), (4.125, 8.875), (4.125, 7.875)]]))

    assert face_tools.hb_faces_are_touching(face, triangle, 0.625)
    assert face_tools.hb_faces_are_touching(triangle, face, 0.625)


def test_detailed_face_inside_another_is_found_with_few_comparisons(monkeypatch):
    def circle(_radius):
        angles = [2 * math.pi * i / 500 for i in range(500)]
        return Shade("circle", Face3D([Point3D(_radius * math.cos(a), _radius * math.sin(a)) for a in angles]))

    calls = []
    are_coincident = face_tools.points_are_coincident
    monkeypatch.setattr(face_tools, "points_are_coincident", lambda *args: calls.append(1) or are_coincident(*args))

    assert _touching(circle(10), circle(1))
    assert len(calls) < 1_000


@pytest.mark.parametrize("x, expected", [(4, False), (2.00101, False), (2.001, True), (2, True)])
def test_face_in_a_hole_touches_only_at_the_edge_of_the_hole(x, expected):
    large = _rectangle(0, 0, 10, 10, _hole=(2, 2, 6, 6))

    assert _touching(large, _rectangle(x, 4, 1, 1)) == expected


def test_touching_matches_the_distance_between_random_rectangles():
    rand = random.Random(0)
    expected_answers = []
    for _ in range(500):
        a, b = [
            [rand.randrange(12) + rand.choice([0, 0.0005, 0.002]) for _ in range(2)] + rand.choices([1, 2, 5, 9], k=2)
            for _ in range(2)
        ]
        gap_x = max(a[0] - b[0] - b[2], b[0] - a[0] - a[2], 0)
        gap_y = max(a[1] - b[1] - b[3], b[1] - a[1] - a[3], 0)
        expected_answers.append((gap_x**2 + gap_y**2) ** 0.5 < 0.001)

        assert _touching(_rectangle(*a, rand.randrange(4)), _rectangle(*b, rand.randrange(4))) == expected_answers[-1]
    assert 100 < sum(expected_answers) < 400


def test_distant_face_is_not_touching_if_ladybug_reports_its_vertex_as_inside():
    # -- Ladybug follows a ray in the direction (1, 0.00001), which here goes exactly through a corner
    face, distant = _rectangle(0, 0, 1, 1), _rectangle(-2, -0.00001, 1, 1)

    assert any(face.geometry.is_point_on_face(v, 0.001) for v in distant.vertices)
    assert not _touching(face, distant)
