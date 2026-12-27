from honeybee.face import Face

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
