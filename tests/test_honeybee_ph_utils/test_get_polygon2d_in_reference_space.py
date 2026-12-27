import pytest
from ladybug_geometry.geometry2d.pointvector import Point2D
from ladybug_geometry.geometry2d.polygon import Polygon2D
from ladybug_geometry.geometry3d.face import Face3D
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph_utils.polygon2d_tools import merge_lbt_face_polygons

TOL = 0.1


def test_merge_two_face3Ds_overlapping_merge_into_one() -> None:
    f1 = Face3D(
        [Point3D(0, 0, 0), Point3D(10, 0, 0), Point3D(10, 10, 0), Point3D(0, 10, 0)],
        Plane(Point3D(0, 0, 1), Point3D(0, 0, 0)),
    )

    f2 = Face3D(
        [Point3D(0, 8, 0), Point3D(20, 8, 0), Point3D(20, 18, 0), Point3D(0, 18, 0)],
        Plane(Point3D(0, 0, 1), Point3D(0, 8, 0)),
    )

    merged_polygon2D = merge_lbt_face_polygons([f1, f2], TOL)
    assert len(merged_polygon2D) == 1
    assert merged_polygon2D[0].area == pytest.approx(280, abs=TOL)
    assert len(merged_polygon2D[0].vertices) == 6


def test_merge_two_face3Ds_separated_do_not_merge() -> None:
    f1 = Face3D(
        [Point3D(0, 0, 0), Point3D(10, 0, 0), Point3D(10, 10, 0), Point3D(0, 10, 0)],
        Plane(Point3D(0, 0, 1), Point3D(0, 0, 0)),
    )

    f2 = Face3D(
        [Point3D(0, 15, 0), Point3D(20, 15, 0), Point3D(20, 25, 0), Point3D(0, 25, 0)],
        Plane(Point3D(0, 0, 1), Point3D(0, 15, 0)),
    )

    merged_polygon2D = merge_lbt_face_polygons([f1, f2], TOL)
    assert len(merged_polygon2D) == 2
    assert merged_polygon2D[0].area == pytest.approx(100, abs=TOL)
    assert merged_polygon2D[1].area == pytest.approx(200, abs=TOL)
    assert len(merged_polygon2D[0].vertices) == 4
    assert len(merged_polygon2D[1].vertices) == 4


def test_result_is_empty_if_the_union_fails() -> None:
    """Ladybug's union stops with an error here. The polygons inside the first one must not look like holes in it."""
    corners_and_sizes = [
        (0, 0, 1, 1),
        (0.0013, 0.0017, 0.5, 0.0012),
        (0.0004, 0.0006, 0.0016, 0.5),
        (0.1, 0.1, 0.8, 0.8),
    ]
    faces = [Face3D.from_rectangle(w, h, Plane(o=Point3D(x, y, 0))) for x, y, w, h in corners_and_sizes]
    with pytest.raises(Exception, match="Zero-length segment"):
        Polygon2D.boolean_union_all([Polygon2D([Point2D(p.x, p.y) for p in f.vertices]) for f in faces], 0.001)

    assert merge_lbt_face_polygons(faces, 0.001) == []


def test_faces_with_different_normals_are_not_merged() -> None:
    f1 = Face3D.from_rectangle(10, 10, Plane(o=Point3D(0, 0, 0)))
    f2 = Face3D.from_rectangle(10, 10, Plane(Vector3D(0, 1, 1), Point3D(0, 10, 0)))

    assert merge_lbt_face_polygons([f1, f2], TOL) == []
