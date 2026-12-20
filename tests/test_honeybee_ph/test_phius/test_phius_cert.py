import pytest
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph import phius


def test_phius_cert():
    phius_cert = phius.PhiusCertification()
    assert phius_cert


def test_phius_cert_serialization_default():
    phius_cert = phius.PhiusCertification()
    d = phius_cert.to_dict()
    new_obj = phius.PhiusCertification.from_dict(d)

    assert new_obj.user_data == {}
    assert new_obj.to_dict() == d


def test_phius_cert_serialization_customized():
    phius_cert = phius.PhiusCertification()

    # -- Customize / reset the attrs
    phius_cert.certification_program = 3
    phius_cert.localization_selection_type = 1

    phius_cert.PHIUS2021_heating_demand = 446.7
    phius_cert.PHIUS2021_cooling_demand = 123.4
    phius_cert.PHIUS2021_heating_load = 12.3
    phius_cert.PHIUS2021_cooling_load = 45.6

    phius_cert.building_status.value = 2
    phius_cert.building_type.value = 3

    phius_cert.int_gains_evap_per_person = 45
    phius_cert.int_gains_flush_heat_loss = False
    phius_cert.int_gains_num_toilets = 2
    phius_cert.int_gains_toilet_room_util_pat = None
    phius_cert.int_gains_use_school_defaults = True
    phius_cert.int_gains_dhw_marginal_perf_ratio = None

    phius_cert.icfa_override = 345.67

    phius_cert.user_data["test_key"] = "test_value"

    d = phius_cert.to_dict()
    new_obj = phius.PhiusCertification.from_dict(d)

    assert "test_key" in new_obj.user_data
    assert new_obj.to_dict() == d
    assert new_obj.localization_selection_type == 1
    assert new_obj.duplicate().localization_selection_type == 1


def test_certification_program_numbers():
    program = phius.PhiusBuildingCertificationProgram()
    numbers = {name: phius.PhiusBuildingCertificationProgram(name).number for name in program.allowed_upper}

    assert numbers == {
        "1-DEFAULT": 1,
        "2-PHIUS 2015": 2,
        "3-PHIUS 2018": 3,
        "4-ITALIAN": 4,
        "5-PHIUS 2018 CORE": 5,
        "6-PHIUS 2018 ZERO": 6,
        "7-PHIUS 2021 CORE": 7,
        "8-PHIUS 2021 ZERO": 8,
        "9-PHIUS 2024 CORE": 9,
        "10-PHIUS 2024 ZERO": 10,
    }


def test_default_certification_program_is_phius_2021_core():
    assert phius.PhiusCertification().certification_program.number == 7


@pytest.mark.parametrize(
    "user_input, value, number",
    [
        (9, "9-PHIUS 2024 CORE", 9),
        ("9-Phius 2024 CORE", "9-PHIUS 2024 CORE", 9),
        (10, "10-PHIUS 2024 ZERO", 10),
        ("10", "10-PHIUS 2024 ZERO", 10),
        ("10-Phius 2024 ZERO", "10-PHIUS 2024 ZERO", 10),
    ],
)
def test_phius_2024_certification_program_round_trip(user_input, value, number):
    phius_cert = phius.PhiusCertification()
    phius_cert.certification_program = user_input
    d = phius_cert.to_dict()
    new_obj = phius.PhiusCertification.from_dict(d)

    assert d["certification_program"] == {"value": value}
    assert new_obj.certification_program.number == number
    assert new_obj.duplicate().certification_program.number == number


def test_move_phius_cert():
    phius_cert = phius.PhiusCertification()
    new_cert = phius_cert.move(Vector3D(1, 2, 3))

    assert new_cert.to_dict() == phius_cert.to_dict()


def test_rotate_phius_cert():
    phius_cert = phius.PhiusCertification()
    new_cert = phius_cert.rotate(Vector3D(0, 0, 0), 90, Point3D(0, 0, 0))

    assert new_cert.to_dict() == phius_cert.to_dict()


def test_rotate_xy_phius_cert():
    phius_cert = phius.PhiusCertification()
    new_cert = phius_cert.rotate_xy(90, Point3D(0, 0, 0))

    assert new_cert.to_dict() == phius_cert.to_dict()


def test_reflect_phius_cert():
    phius_cert = phius.PhiusCertification()
    new_cert = phius_cert.reflect(Plane(Vector3D(0, 0, 1), Point3D(0, 0, 0)))

    assert new_cert.to_dict() == phius_cert.to_dict()


def test_scale_phius_cert():
    phius_cert = phius.PhiusCertification()
    new_cert = phius_cert.scale(2, Point3D(0, 0, 0))
    assert new_cert.to_dict() == phius_cert.to_dict()

    phius_cert.icfa_override = 100
    new_cert = phius_cert.scale(2, Point3D(0, 0, 0))

    assert new_cert.to_dict() != phius_cert.to_dict()
    assert new_cert.icfa_override == 200


@pytest.mark.parametrize(
    "name, new_value",
    [
        ("certification_program", 9),
        ("building_category_type", 2),
        ("building_use_type", 4),
        ("building_status", 2),
        ("building_type", 2),
    ],
)
def test_phius_cert_duplicate_has_its_own_enums(name, new_value):
    original = phius.PhiusCertification()
    before = getattr(original, name).number
    copy_ = original.duplicate()

    enum = getattr(copy_, name)
    enum.value = new_value

    assert getattr(original, name).number == before
    assert getattr(copy_, name).number == new_value


@pytest.mark.parametrize(
    "base_patch",
    [
        {},
        {"identifier": None, "display_name": None},
    ],
)
def test_phius_cert_from_dict_missing_or_none_identifier_keeps_generated_uuid(base_patch):
    d = phius.PhiusCertification().to_dict()
    del d["identifier"]
    del d["display_name"]
    d.update(base_patch)

    restored = phius.PhiusCertification.from_dict(d)

    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.display_name == restored.identifier


def test_phius_cert_from_dict_explicit_identifier_and_empty_display_name():
    d = phius.PhiusCertification().to_dict()
    d["identifier"] = "custom-phius-id"
    del d["display_name"]
    restored = phius.PhiusCertification.from_dict(d)
    assert restored.identifier == "custom-phius-id"
    assert restored.display_name == "custom-phius-id"

    d["display_name"] = ""
    restored_empty = phius.PhiusCertification.from_dict(d)
    assert restored_empty.display_name == ""
    assert restored_empty.to_dict()["display_name"] == ""


def test_phius_cert_from_dict_copies_and_defaults_user_data():
    d = phius.PhiusCertification().to_dict()
    d["user_data"] = {"k": "v"}
    restored = phius.PhiusCertification.from_dict(d)
    d["user_data"]["k"] = "mutated"
    assert restored.user_data == {"k": "v"}

    d["user_data"] = None
    assert phius.PhiusCertification.from_dict(d).user_data == {}
