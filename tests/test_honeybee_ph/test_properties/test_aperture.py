import copy

import pytest
from honeybee.aperture import Aperture
from honeybee.face import Face
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import Face3D, Point3D

from honeybee_energy_ph.construction.window import PhApertureInstallType
from honeybee_ph.properties import aperture


def _install_type(_name, _psi):
    install_type = PhApertureInstallType(_name)
    install_type.display_name = _name
    install_type.psi_install = _psi
    return install_type


def test_default_aperture_prop():
    a1 = aperture.AperturePhProperties(_host=None)
    assert a1


def test_default_aperture_prop_round_trip():
    a1 = aperture.AperturePhProperties(_host=None)
    d1 = a1.to_dict()

    a2 = aperture.AperturePhProperties.from_dict(d1["ph"], a1.host)
    assert a2.to_dict() == d1


def test_from_legacy_dict_uses_default_install_depth():
    a1 = aperture.AperturePhProperties(_host=None)
    aperture_dict = a1.to_dict()["ph"]
    del aperture_dict["install_depth"]

    a2 = aperture.AperturePhProperties.from_dict(aperture_dict, a1.host)

    assert a2.install_depth == 0.1016


def test_duplicate_empty_prop_dict():
    a1 = aperture.AperturePhProperties(_host=None)
    a2 = a1.duplicate()
    assert a2.to_dict() == a1.to_dict()


# -----------------------------------------------------------------------------
# -- AperturePsiInstalls


def test_default_AperturePsiInstalls():
    installs = aperture.AperturePsiInstalls()
    assert installs.any_assigned is False
    for side in aperture.AperturePsiInstalls.SIDES:
        assert installs.get_side(side) is None
    assert installs.to_dict() == {}
    assert repr(installs) == str(installs)
    assert installs.ToString() == str(installs)


def test_AperturePsiInstalls_get_side_invalid_raises():
    installs = aperture.AperturePsiInstalls()
    with pytest.raises(ValueError):
        installs.get_side("middle")


def test_AperturePsiInstalls_partial_assignment_roundtrip():
    installs = aperture.AperturePsiInstalls()
    installs.left = _install_type("Party Wall", 0.0)
    installs.top = _install_type("Buried Head", 0.052)
    assert installs.any_assigned is True

    d = installs.to_dict()
    assert set(d.keys()) == {"left", "top"}

    new_installs = aperture.AperturePsiInstalls.from_dict(d)
    assert new_installs.left is not None
    assert new_installs.left.psi_install == 0.0
    assert new_installs.left.display_name == "Party Wall"
    assert new_installs.top is not None
    assert new_installs.top.psi_install == 0.052
    assert new_installs.right is None
    assert new_installs.bottom is None
    assert new_installs.to_dict() == d


def test_AperturePsiInstalls_duplicate_is_deep():
    installs = aperture.AperturePsiInstalls()
    installs.right = _install_type("Mid-Wall", 0.04)

    new_installs = installs.duplicate()
    assert new_installs.right is not None
    assert new_installs.right is not installs.right
    assert new_installs.right.psi_install == 0.04
    assert new_installs.to_dict() == installs.to_dict()


# -----------------------------------------------------------------------------
# -- AperturePhProperties w/ install_types


def test_aperture_prop_with_install_types_round_trip():
    a1 = aperture.AperturePhProperties(_host=None)
    a1.install_types.bottom = _install_type("Sill Angle", 0.061)
    d1 = a1.to_dict()
    assert "install_types" in d1["ph"]

    a2 = aperture.AperturePhProperties.from_dict(d1["ph"], a1.host)
    assert a2.install_types.bottom is not None
    assert a2.install_types.bottom.psi_install == 0.061
    assert a2.install_types.top is None
    assert a2.to_dict() == d1


def test_aperture_prop_without_install_types_writes_no_key():
    """No assignments -> no 'install_types' key -> old-HBJSON output unchanged."""
    a1 = aperture.AperturePhProperties(_host=None)
    assert "install_types" not in a1.to_dict()["ph"]


def test_aperture_prop_from_legacy_dict_without_install_types():
    """Old HBJSON without the install_types key loads with all sides None."""
    a1 = aperture.AperturePhProperties(_host=None)
    aperture_dict = a1.to_dict()["ph"]
    assert "install_types" not in aperture_dict

    a2 = aperture.AperturePhProperties.from_dict(aperture_dict, a1.host)
    assert a2.install_types.any_assigned is False


def test_duplicate_aperture_prop_with_install_types():
    a1 = aperture.AperturePhProperties(_host=None)
    a1.install_types.left = _install_type("Party Wall", 0.0)

    a2 = a1.duplicate()
    assert a2.install_types.left is not None
    assert a2.install_types.left is not a1.install_types.left
    assert a2.to_dict() == a1.to_dict()


def test_apply_properties_from_dict_with_install_types():
    a1 = aperture.AperturePhProperties(_host=None)
    a1.install_types.right = _install_type("Jamb @ Masonry", 0.085)
    aperture_dict = a1.to_dict()["ph"]

    a2 = aperture.AperturePhProperties(_host=None)
    a2.apply_properties_from_dict(aperture_dict)
    assert a2.install_types.right is not None
    assert a2.install_types.right.psi_install == 0.085
    assert a2.install_types.right.display_name == "Jamb @ Masonry"


def test_apply_properties_from_dict_without_install_types():
    a1 = aperture.AperturePhProperties(_host=None)
    aperture_dict = a1.to_dict()["ph"]

    a2 = aperture.AperturePhProperties(_host=None)
    a2.apply_properties_from_dict(aperture_dict)
    assert a2.install_types.any_assigned is False


def test_hb_aperture_duplicate_carries_install_types():
    """The registered properties-plugin path: Aperture.duplicate() -> properties.ph.duplicate()."""
    from honeybee.aperture import Aperture
    from ladybug_geometry.geometry3d.face import Face3D
    from ladybug_geometry.geometry3d.pointvector import Point3D

    hb_aperture = Aperture(
        "test_aperture",
        Face3D([Point3D(0, 0, 0), Point3D(1, 0, 0), Point3D(1, 0, 1), Point3D(0, 0, 1)]),
    )
    hb_aperture.properties.ph.install_types.top = _install_type("Buried Head", 0.0)

    new_aperture = hb_aperture.duplicate()
    new_installs = new_aperture.properties.ph.install_types
    assert new_installs.top is not None
    assert new_installs.top is not hb_aperture.properties.ph.install_types.top
    assert new_installs.top.psi_install == 0.0
    assert new_installs.any_assigned is True


# TODO: Test with spaces, scale, ...


# -----------------------------------------------------------------------------
# -- Loading an HB Model


def _model_with_apertures_in_and_out_of_a_room():
    def _geometry(z):
        return Face3D([Point3D(0, 0, z), Point3D(5, 0, z), Point3D(5, 5, z), Point3D(0, 5, z)])

    room = Room.from_box("Test_Room", 5, 5, 3)
    room.faces[1].apertures_by_ratio(0.3)
    orphaned_face = Face("Orphaned_Face", _geometry(6))
    orphaned_face.apertures_by_ratio(0.3)
    orphaned_aperture = Aperture("Orphaned_Aperture", _geometry(9))
    return Model("Test_Model", [room], orphaned_faces=[orphaned_face], orphaned_apertures=[orphaned_aperture])


def _aperture_dicts(model_dict):
    """The dict of each Aperture: in the HB Room, in the orphaned Face, and orphaned."""
    return [
        model_dict["rooms"][0]["faces"][1]["apertures"][0],
        model_dict["orphaned_faces"][0]["apertures"][0],
        model_dict["orphaned_apertures"][0],
    ]


def test_model_round_trip_keeps_the_ph_values_of_every_aperture():
    model = _model_with_apertures_in_and_out_of_a_room()
    assert len(model.apertures) == 3
    for i, ap in enumerate(model.apertures, start=1):
        ap.properties.ph.id_num = i
        ap.properties.ph.winter_shading_factor = i / 10
        ap.properties.ph.install_types.top = _install_type("Install_{}".format(i), i / 100)

    d1 = model.to_dict()
    model2 = Model.from_dict(d1)

    for ap, ap2 in zip(model.apertures, model2.apertures):
        assert ap2.identifier == ap.identifier
        assert ap2.properties.ph.to_dict() == ap.properties.ph.to_dict()


def test_applying_blank_properties_clears_existing_shading_dimensions_and_install_types():
    model = _model_with_apertures_in_and_out_of_a_room()
    blank = model.to_dict()
    for ap in model.apertures:
        ap.properties.ph.shading_dimensions = aperture.ShadingDimensions()
        ap.properties.ph.shading_dimensions.d_over = 0.7
        ap.properties.ph.install_types.top = _install_type("Buried Head", 0.05)

    model.properties.ph.apply_properties_from_dict(blank)

    for ap in model.apertures:
        assert ap.properties.ph.shading_dimensions is None
        assert ap.properties.ph.install_types.any_assigned is False
    assert model.to_dict() == blank


@pytest.mark.parametrize("ph_dict", [None, {}, {"type": "AperturePhPropertiesAbridged"}])
def test_model_loads_apertures_with_a_missing_or_incomplete_ph_dict(ph_dict):
    d1 = _model_with_apertures_in_and_out_of_a_room().to_dict()
    for ap_dict in _aperture_dicts(d1):
        del ap_dict["properties"]["ph"]
        if ph_dict is not None:
            ap_dict["properties"]["ph"] = ph_dict

    model = Model.from_dict(d1)

    default = aperture.AperturePhProperties(_host=None).to_dict()
    assert [ap.properties.ph.to_dict() for ap in model.apertures] == [default] * 3


_SHADING_KEYS = ["d_hori", "h_hori", "d_reveal", "o_reveal", "d_over", "o_over"]
_INSTALL_TYPE_DEFAULTS = {
    "id_num": 0,
    "identifier": "_unnamed_install_type_",
    "display_name": "Mid-wall",  # -- The identifier, when there is no display_name
    "user_data": {},
    "psi_install": 0.0,
    "source": "",
}


@pytest.mark.parametrize(
    "group, key, default",
    [("shading_dims", k, None) for k in _SHADING_KEYS]
    + [("install_types", k, v) for k, v in sorted(_INSTALL_TYPE_DEFAULTS.items())],
)
def test_model_loads_apertures_with_an_incomplete_nested_ph_dict(group, key, default):
    model = _model_with_apertures_in_and_out_of_a_room()
    for ap in model.apertures:
        ap.properties.ph.shading_dimensions = aperture.ShadingDimensions()
        for i, k in enumerate(_SHADING_KEYS, start=1):
            setattr(ap.properties.ph.shading_dimensions, k, i / 10)
        install_type = _install_type("Mid-wall", 0.05)
        install_type.id_num = 7
        install_type.display_name = "Mid-wall (display)"
        install_type.source = "Test"
        install_type.user_data = {"note": "Test"}
        ap.properties.ph.install_types.top = install_type

    def _nested(ph_dict):
        return ph_dict["shading_dims"] if group == "shading_dims" else ph_dict["install_types"]["top"]

    expected = [copy.deepcopy(ap.properties.ph.to_dict()["ph"]) for ap in model.apertures]
    for ph_dict in expected:
        _nested(ph_dict)[key] = default

    d1 = model.to_dict()
    for ap_dict in _aperture_dicts(d1):
        del _nested(ap_dict["properties"]["ph"])[key]

    apertures = Model.from_dict(d1).apertures

    # -- Only the missing value takes its default, and the Aperture can still be duplicated.
    assert [ap.properties.ph.to_dict()["ph"] for ap in apertures] == expected
    assert [ap.duplicate().properties.ph.to_dict()["ph"] for ap in apertures] == expected
