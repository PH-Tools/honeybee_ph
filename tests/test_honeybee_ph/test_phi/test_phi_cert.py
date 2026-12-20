import pytest
from ladybug_geometry.geometry3d.plane import Plane
from ladybug_geometry.geometry3d.pointvector import Point3D, Vector3D

from honeybee_ph import phi
from honeybee_ph_utils.enumerables import ValueNotAllowedError


def test_phi_cert():
    phi_cert = phi.PhiCertification()
    assert phi_cert


def test_phi_cert_serialization_default():
    phi_cert = phi.PhiCertification()
    d = phi_cert.to_dict()
    new_obj = phi.PhiCertification.from_dict(d)

    assert new_obj.to_dict() == d


def test_phi_cert_serialization_with_user_data():
    phi_cert = phi.PhiCertification()
    phi_cert.user_data["test_key"] = "test_value"
    d = phi_cert.to_dict()
    new_obj = phi.PhiCertification.from_dict(d)

    assert "test_key" in new_obj.user_data
    assert new_obj.to_dict() == d


def test_phi_cert_serialization_customized():
    phi_cert = phi.PhiCertification(phpp_version=9)

    phi_cert_attributes = phi_cert.attributes  # type: phi.PHPPSettings9
    phi_cert_attributes.building_category_type = "1"
    phi_cert_attributes.ihg_type = "1"
    phi_cert_attributes.tfa_override = 436.89

    d = phi_cert.to_dict()
    new_obj = phi.PhiCertification.from_dict(d)

    assert new_obj.to_dict() == d


def test_move_phi_cert():
    phi_cert = phi.PhiCertification()
    new_cert = phi_cert.move(Vector3D(1, 2, 3))

    assert new_cert.to_dict() == phi_cert.to_dict()


def test_rotate_phi_cert():
    phi_cert = phi.PhiCertification()
    new_cert = phi_cert.rotate(Vector3D(0, 0, 0), 90, Point3D(0, 0, 0))

    assert new_cert.to_dict() == phi_cert.to_dict()


def test_rotate_xy_phi_cert():
    phi_cert = phi.PhiCertification()
    new_cert = phi_cert.rotate_xy(90, Point3D(0, 0, 0))

    assert new_cert.to_dict() == phi_cert.to_dict()


def test_reflect_phi_cert():
    phi_cert = phi.PhiCertification()
    new_cert = phi_cert.reflect(Plane(Vector3D(0, 0, 1), Point3D(0, 0, 0)))

    assert new_cert.to_dict() == phi_cert.to_dict()


def test_scale_phi_cert():
    phi_cert = phi.PhiCertification()
    new_cert = phi_cert.scale(2, Point3D(0, 0, 0))
    assert new_cert.to_dict() == phi_cert.to_dict()

    phi_cert.attributes.tfa_override = 100
    new_cert = phi_cert.scale(2, Point3D(0, 0, 0))
    assert new_cert.to_dict() != phi_cert.to_dict()
    assert new_cert.attributes.tfa_override == 200


def test_phi_cert_serialization_default_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)
    phi_cert_attributes = phi_cert.attributes

    default_cert = phi_cert.to_dict()
    new_obj = phi.PhiCertification.from_dict(default_cert)

    assert new_obj.phpp_version == 10  # verify top level phpp_version=10 rebuilds
    assert new_obj.attributes.phpp_version == phi_cert_attributes.phpp_version
    assert new_obj.phpp_version == phi_cert.phpp_version


def test_phi_cert_serialization_legacy_v10_without_top_level_version():
    phi_cert = phi.PhiCertification(phpp_version=10)
    legacy_cert = phi_cert.to_dict()
    del legacy_cert["phpp_version"]

    new_obj = phi.PhiCertification.from_dict(legacy_cert)

    assert (
        new_obj.phpp_version == 10
    )  # fall back test: rebuild cert from dictionary with no top level phpp version based on its .attributes phpp version.
    assert new_obj.attributes.phpp_version == 10


def test_phi_cert_serialization_legacy_v10_with_malformed_top_level_version():
    phi_cert = phi.PhiCertification(phpp_version=10)
    legacy_cert = phi_cert.to_dict()
    legacy_cert["phpp_version"] = "phppv10"

    new_obj = phi.PhiCertification.from_dict(legacy_cert)

    assert (
        new_obj.phpp_version == 10
    )  # fall back test: rebuild cert from dictionary with no top level phpp version based on its .attributes phpp version.
    assert new_obj.attributes.phpp_version == 10


def test_phi_cert_serialization_customized_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)

    phi_cert_attributes = phi_cert.attributes  # type: phi.PHPPSettings10
    phi_cert_attributes.building_use_type = "10"  # invalid input 11 test in test_invalid_entry_in_phi_cert_v10
    phi_cert_attributes.ihg_type = (
        "1-USER-DEFINED"  # invalid input eg "1-BANANA" test in test_invalid_entry_in_phi_cert_v10
    )
    phi_cert_attributes.certification_class = "10"
    phi_cert_attributes.certification_type = "10"
    phi_cert_attributes.primary_energy_type = "1"
    phi_cert_attributes.retrofit_type = "1"
    phi_cert_attributes.tfa_override = 436.89

    default_cert = phi_cert.to_dict()
    new_obj = phi.PhiCertification.from_dict(default_cert)  # round trip to check serialization survival

    assert new_obj.attributes.phpp_version == phi_cert_attributes.phpp_version
    assert new_obj.attributes.building_use_type == phi_cert_attributes.building_use_type
    assert new_obj.attributes.ihg_type == phi_cert_attributes.ihg_type
    assert new_obj.attributes.certification_class == phi_cert_attributes.certification_class
    assert new_obj.attributes.certification_type == phi_cert_attributes.certification_type
    assert new_obj.attributes.primary_energy_type == phi_cert_attributes.primary_energy_type
    assert new_obj.attributes.retrofit_type == phi_cert_attributes.retrofit_type
    assert new_obj.attributes.tfa_override == phi_cert_attributes.tfa_override


def test_invalid_entry_in_phi_cert_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)
    phi_cert_attributes = phi_cert.attributes  # type: phi.PHPPSettings10

    with pytest.raises(Exception):
        phi_cert_attributes.building_use_type = "11"  # test invalid input fails

    with pytest.raises(Exception):
        phi_cert_attributes.ihg_type = "1-BANANA"  # test valid .number but invalid string fails


def test_phi_cert_none_type_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)
    phi_cert_attributes = phi_cert.attributes

    default_cert = phi_cert.to_dict()

    phi_cert_attributes.ihg_type = ""
    empty_cert = phi_cert.to_dict()
    assert empty_cert == default_cert  # empty value returns default value

    """phi_cert_attributes.ihg_type = "0"
    zero_cert = phi_cert.to_dict()
    assert zero_cert == default_cert"""  # Currently Fails: zero value not behaving the same as empty string and None type inputs. GH Component returns default enum on canvas output as expected, but Phi.py serialization loops around to last enum value on the allowed enums

    phi_cert_attributes.ihg_type = None
    none_cert = phi_cert.to_dict()

    assert none_cert == default_cert  # none value returns default value


def test_rejected_enum_assignment_leaves_previous_value_intact_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)
    phi_cert_attributes = phi_cert.attributes  # type: phi.PHPPSettings10

    starting_value = phi_cert_attributes.building_use_type.value

    with pytest.raises(Exception):
        phi_cert_attributes.building_use_type = 1  # a '_' padding slot in the allowed list

    assert phi_cert_attributes.building_use_type.value == starting_value
    assert phi_cert.to_dict()["attributes"]["building_use_type"] == starting_value


def test_falsy_assignment_after_rejected_assignment_v10():
    phi_cert = phi.PhiCertification(phpp_version=10)
    phi_cert_attributes = phi_cert.attributes  # type: phi.PHPPSettings10

    default_cert = phi_cert.to_dict()

    with pytest.raises(Exception):
        phi_cert_attributes.building_use_type = 1  # a '_' padding slot in the allowed list

    phi_cert_attributes.building_use_type = None  # an un-connected GH input
    assert phi_cert.to_dict() == default_cert


@pytest.mark.parametrize("phpp_version", [9, 10])
def test_phpp_settings_from_dict_without_tfa_override(phpp_version):
    # -- 'tfa_override' was added in v1.25.2; older HBJSON lacks it
    d = phi.PhiCertification(phpp_version=phpp_version).to_dict()
    del d["attributes"]["tfa_override"]
    cert = phi.PhiCertification.from_dict(d)
    assert cert.phpp_version == phpp_version
    assert cert.attributes.tfa_override is None


def test_phi_cert_from_legacy_flat_dict():
    # -- Before v1.3.2 the settings were written flat, as private keys holding value dicts
    legacy = {
        "_building_category_type": {"value": "2-NON-RESIDENTIAL BUILDING"},
        "_certification_type": {"value": "2-ENERPHIT"},
        "_retrofit_type": {"value": "2-RETROFIT"},
    }
    cert = phi.PhiCertification.from_dict(legacy)
    assert cert.phpp_version == 9
    assert cert.attributes.building_category_type.value == "2-NON-RESIDENTIAL BUILDING"
    assert cert.attributes.certification_type.value == "2-ENERPHIT"
    assert cert.attributes.retrofit_type.value == "2-RETROFIT"
    assert cert.attributes.certification_class.value == "1-CLASSIC"  # -- missing: default kept


def test_phi_cert_from_legacy_flat_dict_restores_and_isolates_base_attrs():
    legacy = {
        "_certification_type": {"value": "2-ENERPHIT"},
        "identifier": "legacy-phi-id",
        "display_name": "",
        "user_data": {"origin": "legacy"},
    }
    cert = phi.PhiCertification.from_dict(legacy)
    legacy["user_data"]["origin"] = "mutated"

    assert cert.identifier == "legacy-phi-id"
    assert cert.display_name == ""
    assert cert.user_data == {"origin": "legacy"}

    legacy_nulls = {
        "_certification_type": {"value": "2-ENERPHIT"},
        "identifier": None,
        "display_name": None,
        "user_data": None,
    }
    cert_nulls = phi.PhiCertification.from_dict(legacy_nulls)
    assert cert_nulls.identifier
    assert cert_nulls.identifier != "None"
    assert cert_nulls.display_name == cert_nulls.identifier
    assert cert_nulls.user_data == {}


@pytest.mark.parametrize("bad", [{"certification_type": "2-ENERPHIT"}, {"_certification_type": {}}])
def test_phi_cert_from_unrecognized_dict_raises(bad):
    # -- Only a dict carrying the pre-v1.3.2 '_<setting>' keys takes the legacy path
    with pytest.raises(KeyError):
        phi.PhiCertification.from_dict(bad)


@pytest.mark.parametrize(
    "settings_cls, attr_name, placeholder_slots",
    [
        (phi.PHPPSettings9, "building_use_type", [1, 9, 13, 19, "1", " 13 ", 9.0, "_"]),
        (phi.PHPPSettings10, "building_use_type", [1, 9, 11, 13, 19, "11", " 1 ", 11.0, "_"]),
        (phi.PHPPSettings10, "certification_type", [1, 9, 11, 20, 23, 31, 39, "11", " 20 ", 1.0, "_"]),
        (phi.PHPPSettings10, "certification_class", [1, 9, 12, 19, 21, 29, "12", " 21 ", 12.0, "_"]),
    ],
)
def test_phi_dynamic_enums_reject_placeholders_on_init_and_mutation(settings_cls, attr_name, placeholder_slots):
    settings = settings_cls()
    enum_obj = getattr(settings, attr_name)
    enum_cls = type(enum_obj)
    starting_value = enum_obj.value
    starting_number = enum_obj.number

    for invalid in placeholder_slots:
        with pytest.raises(ValueNotAllowedError) as init_exc:
            enum_cls(invalid)
        assert "'_'" not in str(init_exc.value)

        with pytest.raises(ValueNotAllowedError) as mutate_exc:
            enum_obj.value = invalid
        assert "'_'" not in str(mutate_exc.value)
        assert enum_obj.value == starting_value
        assert enum_obj.number == starting_number

        with pytest.raises(ValueNotAllowedError) as desc_exc:
            setattr(settings, attr_name, invalid)
        assert "'_'" not in str(desc_exc.value)
        assert getattr(settings, attr_name).value == starting_value


@pytest.mark.parametrize(
    "phpp_version, attr_name, valid_number, expected_value",
    [
        (9, "building_use_type", 21, "21-SCHOOL"),
        (10, "building_use_type", 20, "20-NON-RES BUILDING: OFFICE/ADMINISTRATION"),
        (10, "certification_type", 22, "22-ENERPHIT (ENERGY DEMAND METHOD)"),
        (10, "certification_class", 30, "30-PREMIUM | PER (RENEWABLE)"),
    ],
)
def test_phi_dynamic_enums_accept_valid_values_and_round_trip(phpp_version, attr_name, valid_number, expected_value):
    cert = phi.PhiCertification(phpp_version=phpp_version)
    setattr(cert.attributes, attr_name, valid_number)
    assert getattr(cert.attributes, attr_name).value == expected_value
    assert getattr(cert.attributes, attr_name).number == valid_number

    restored = phi.PhiCertification.from_dict(cert.to_dict())
    assert getattr(restored.attributes, attr_name).value == expected_value
    assert getattr(restored.attributes, attr_name).number == valid_number
    assert restored.to_dict() == cert.to_dict()


@pytest.mark.parametrize(
    "base_patch",
    [
        {},
        {"identifier": None, "display_name": None},
    ],
)
def test_phi_cert_from_dict_missing_or_none_identifier_keeps_generated_uuid(base_patch):
    d = phi.PhiCertification(phpp_version=9).to_dict()
    del d["identifier"]
    del d["display_name"]
    d.update(base_patch)

    restored = phi.PhiCertification.from_dict(d)

    assert restored.identifier
    assert restored.identifier != "None"
    assert restored.display_name == restored.identifier


def test_phi_cert_from_dict_explicit_identifier_empty_display_name_and_empty_dict():
    d = phi.PhiCertification(phpp_version=9).to_dict()
    d["identifier"] = "custom-phi-id"
    del d["display_name"]
    restored = phi.PhiCertification.from_dict(d)
    assert restored.identifier == "custom-phi-id"
    assert restored.display_name == "custom-phi-id"

    d["display_name"] = ""
    restored_empty_name = phi.PhiCertification.from_dict(d)
    assert restored_empty_name.display_name == ""

    empty_cert = phi.PhiCertification.from_dict({})
    assert empty_cert.identifier
    assert empty_cert.identifier != "None"
    assert empty_cert.display_name == empty_cert.identifier


def test_phi_cert_from_dict_copies_and_defaults_user_data():
    d = phi.PhiCertification(phpp_version=9).to_dict()
    d["user_data"] = {"k": "v"}
    restored = phi.PhiCertification.from_dict(d)
    d["user_data"]["k"] = "mutated"
    assert restored.user_data == {"k": "v"}

    d["user_data"] = None
    assert phi.PhiCertification.from_dict(d).user_data == {}
