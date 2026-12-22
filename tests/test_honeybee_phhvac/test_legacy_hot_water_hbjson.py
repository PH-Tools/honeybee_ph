"""Hot-water systems written by released honeybee-ph versions must still load (issue #153).

Fixtures in 'legacy_fixtures/' were written by honeybee-ph 1.25.0, 1.27.4 and 1.28.9;
see 'legacy_fixtures/make_legacy_fixtures.py' for the values each one holds.

'model_ph_composer_piping_honeybee_ph_1_33_92.hbjson' is PH-Composer's synthetic piping test case
(ph-composer-skp 44ee8f4, tests/python/test_piping_sections.py) as it exported it with honeybee-ph 1.33.92.
"""

import json
import os

import pytest
from honeybee.model import Model

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "legacy_fixtures")
FIXTURES = [
    "model_hot_water_honeybee_ph_1_25_0.hbjson",  # -- old pipes ('insulation_thickness_m'), old heater
    "model_hot_water_honeybee_ph_1_27_4.hbjson",  # -- old pipes ('insulation_thickness'), old heater
    "model_hot_water_honeybee_ph_1_28_9.hbjson",  # -- current pipes, old heater
]


def _load(filename):
    with open(os.path.join(FIXTURE_DIR, filename)) as f:
        legacy = json.load(f)
    return Model.from_dict(legacy).rooms[0].properties.ph_hvac.hot_water_system


@pytest.mark.parametrize("filename", FIXTURES)
def test_legacy_heat_pump_water_heater_maps_to_inside(filename):
    heater = list(_load(filename).heaters)[0]
    assert heater.__class__.__name__ == "PhHvacHotWaterHeaterHeatPump_Inside"
    assert heater.percent_coverage == 0.8
    assert heater.annual_COP == 3.1
    assert heater.total_system_perf_ratio == 0.42
    assert heater.annual_energy_factor == 3.6


@pytest.mark.parametrize("filename", FIXTURES)
def test_legacy_pipe_segments_map_to_mm(filename):
    hw = _load(filename)
    trunk = list(hw.distribution_piping)[0]
    segments = {
        "trunk": trunk.pipe_element.segments[0],
        "branch": trunk.branches[0].pipe_element.segments[0],
        "fixture": trunk.branches[0].fixtures[0].segments[0],
        "recirc": list(hw.recirc_piping)[0].segments[0],
    }
    # -- (diameter_mm, insulation_thickness_mm, water_temp_c, material)
    expected = {
        "trunk": (50.8, 19.0, 55.0, "6-PEX"),  # -- index 8 (2in), 0.019 m
        "branch": (15.875, 0.0, 55.0, "6-PEX"),  # -- index 3 (5/8in)
        "fixture": (9.525, 0.0, 55.0, "6-PEX"),  # -- index 1 (3/8in)
        "recirc": (25.4, 25.4, 52.0, "1-COPPER_M"),  # -- index 5 (1in), thickness '1in'
    }
    for name, seg in segments.items():
        diameter_mm, thickness_mm, water_temp_c, material = expected[name]
        assert seg.diameter_mm == pytest.approx(diameter_mm), name
        assert seg.insulation_thickness_mm == pytest.approx(thickness_mm), name
        assert seg.water_temp_c == water_temp_c, name
        assert seg.material.value == material, name
        assert seg.insulation_conductivity == 0.035, name
        assert seg.daily_period == 18, name


@pytest.mark.parametrize("filename", FIXTURES)
def test_legacy_hot_water_model_round_trips(filename):
    with open(os.path.join(FIXTURE_DIR, filename)) as f:
        d = Model.from_dict(json.load(f)).to_dict()
    assert Model.from_dict(d).to_dict() == d


def test_ph_composer_piping_loads_and_saves_as_one_system():
    """PH-Composer gives a Trunk or Branch the identifier of its own pipe element (issue #238)."""
    with open(os.path.join(FIXTURE_DIR, "model_ph_composer_piping_honeybee_ph_1_33_92.hbjson")) as f:
        model = Model.from_dict(json.load(f))

    reloaded = Model.from_dict(json.loads(json.dumps(model.to_dict())))

    for loaded in (model, reloaded):
        (system,) = loaded.properties.ph_hvac.hot_water_systems
        assert all(room.properties.ph_hvac.hot_water_system is system for room in loaded.rooms)
        (trunk,) = system.distribution_piping
        assert trunk.identifier == trunk.pipe_element.identifier
        assert all(b.identifier == b.pipe_element.identifier for b in trunk.branches)
        assert [len(b.fixtures) for b in trunk.branches] == [2, 2, 2]
        assert trunk.pipe_element.length == pytest.approx(9.0)
