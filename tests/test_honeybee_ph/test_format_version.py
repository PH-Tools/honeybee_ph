"""The HB Model's file format: what v2 writes, and how it refuses a file from a later format."""

import copy
import importlib
import json

import pytest
from honeybee.model import Model
from honeybee.properties import ModelProperties
from honeybee.room import Room
from honeybee_energy.lib.programtypes import office_program

from honeybee_ph import _extend_honeybee_ph
from honeybee_ph.properties.model import ModelPhProperties
from honeybee_ph_utils.format_version import FORMAT_VERSION, check_model_format_version


def _data():
    room = Room.from_box("A")
    room.properties.energy.program_type = office_program  # -- Its People carry PH data, read before 'ph'
    return json.loads(json.dumps(Model("m", [room]).to_dict()))


def test_v2_writes_the_format_version_in_both_extensions_and_no_v1_segment_key():
    properties = _data()["properties"]

    assert properties["ph"]["format_version"] == properties["ph_hvac"]["format_version"] == FORMAT_VERSION == 2
    assert len(properties["ph"]["building_segments"]) == 1
    # -- Released 1.x readers require this key, so without it they stop instead of loading no systems.
    assert "bldg_segments" not in properties["ph"]


@pytest.mark.parametrize("extension", ["ph", "ph_hvac"])
def test_a_newer_file_is_refused_with_the_steps_to_fix_it(extension):
    data = _data()
    data["properties"][extension]["format_version"] = 3

    with pytest.raises(ValueError) as error:
        Model.from_dict(data)

    message = str(error.value)
    assert message.startswith("This HB Model was saved by a newer version of Honeybee-PH, in file format 3.")
    assert "reads formats 1 to 2" in message
    assert "hbph_installer.ghx" in message and "restart Rhino" in message
    assert "pip install --upgrade honeybee-ph PHX" in message


@pytest.mark.parametrize("extension", ["ph", "ph_hvac"])
def test_the_version_is_checked_before_a_changed_layout_can_fail(extension):
    data = _data()
    changed = copy.deepcopy(data)
    for load in changed["properties"]["energy"]["program_types"]:
        load["people"]["properties"] = {"type": "PeopleProperties", "ph": {"new": "layout"}}
    changed["properties"][extension] = {"format_version": 3, "everything": ["else", "is", "new"]}
    for room in changed["rooms"]:
        room["properties"]["ph"] = ["new"]
        room["properties"]["ph_hvac"] = "new"

    with pytest.raises(ValueError, match="in file format 3"):
        Model.from_dict(changed)

    # -- Without the version, the same layout does fail earlier, in 'energy'
    changed["properties"][extension] = data["properties"][extension]
    with pytest.raises(Exception, match="Failed to apply energy properties"):
        Model.from_dict(changed)


@pytest.mark.parametrize("version", ["3", 1, 0, 2.5, [3]])
def test_an_invalid_version_is_not_reported_as_a_newer_file(version):
    data = _data()
    data["properties"]["ph"]["format_version"] = version

    with pytest.raises(ValueError, match="invalid Honeybee-PH 'format_version'"):
        Model.from_dict(data)


def test_v2_segments_without_a_version_are_refused():
    data = _data()
    del data["properties"]["ph"]["format_version"]

    with pytest.raises(ValueError, match="'building_segments' but no 'format_version'"):
        ModelPhProperties.load_properties_from_dict(data)


@pytest.mark.parametrize("properties", [None, {}, {"ph": None}, {"energy": {}}])
def test_a_model_without_ph_data_passes(properties):
    check_model_format_version({"properties": properties})


def test_models_still_load_after_the_extension_module_is_reloaded(monkeypatch):
    for name in ("apply_properties_from_dict", "ph", "_ph"):  # -- Put back what the reload replaces
        monkeypatch.setattr(ModelProperties, name, getattr(ModelProperties, name))
    importlib.reload(_extend_honeybee_ph)

    assert len(Model.from_dict(_data()).rooms) == 1
