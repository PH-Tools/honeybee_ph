from honeybee_ph.properties.model import ModelPhProperties
from honeybee_ph.team import ProjectTeam


class FakeHost(object):
    def __init__(self, name="fake_host"):
        self.display_name = name
        self.rooms = []


def test_ModelPhProperties():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    assert model_ph_properties.host == host
    assert model_ph_properties.id_num == 0
    assert model_ph_properties.team != None


def test_ModelPhProperties_duplicate():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    model_ph_properties.id_num = 1
    model_ph_properties.team = ProjectTeam()
    new_model_ph_properties = model_ph_properties.duplicate(host)
    assert new_model_ph_properties.host == host
    assert new_model_ph_properties.id_num == 1
    assert new_model_ph_properties.team != None


def test_ModelPhProperties_bldg_segments_of_an_empty_model():
    host = FakeHost()
    model_ph_properties = ModelPhProperties((host))
    assert model_ph_properties.bldg_segments == []
    assert model_ph_properties.rooms_by_bldg_segment() == []


def test_ModelPhProperties_unabridged_dict_round_trip():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    model_ph_properties.id_num = 1
    model_ph_properties.team = ProjectTeam()
    d1 = model_ph_properties.to_dict(abridged=False)
    new_model_ph_properties = ModelPhProperties.from_dict(d1["ph"], host)
    assert new_model_ph_properties.host == host
    assert new_model_ph_properties.id_num == 1
    assert new_model_ph_properties.team != None


def test_ModelPhProperties_abridged_dict_round_trip():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    model_ph_properties.id_num = 1
    model_ph_properties.team = ProjectTeam()
    d1 = model_ph_properties.to_dict(abridged=True)
    new_model_ph_properties = ModelPhProperties.from_dict(d1["ph"], host)
    assert new_model_ph_properties.host == host
    assert new_model_ph_properties.id_num == 1
    assert new_model_ph_properties.team != None


def test_ModelPhProperties_to_dict_type_names_match_abridged_flag():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)

    assert model_ph_properties.to_dict(abridged=False)["ph"]["type"] == "ModelPhProperties"
    assert model_ph_properties.to_dict(abridged=True)["ph"]["type"] == "ModelPhPropertiesAbridged"


def test_ModelPhProperties_from_dict_accepts_legacy_reversed_type_name():
    """HBJSON written before the Issue #73 fix carries the reversed 'type' name."""
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    model_ph_properties.id_num = 1

    legacy_dict = model_ph_properties.to_dict(abridged=False)["ph"]
    legacy_dict["type"] = "ModelPhPropertiesAbridged"

    new_model_ph_properties = ModelPhProperties.from_dict(legacy_dict, host)
    assert new_model_ph_properties.id_num == 1


def test_ModelPhProperties_load_properties_from_dict():
    host = FakeHost()
    model_ph_properties = ModelPhProperties(host)
    model_ph_properties.id_num = 1
    model_ph_properties.team = ProjectTeam()
    d1 = model_ph_properties.to_dict(abridged=False)
    d2 = {"properties": d1}

    bldg_segments, team = ModelPhProperties.load_properties_from_dict(d2)
    assert bldg_segments == {}
    assert team != None
