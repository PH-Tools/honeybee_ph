"""Models written by released honeybee-ph versions must still load (issue #153).

Fixtures in 'legacy_fixtures/' were written by honeybee-ph 1.3.1 (2022-10) and 1.12.0 (2023-03);
see 'legacy_fixtures/make_legacy_fixtures.py'.
"""

import json
import os

import pytest
from honeybee.model import Model

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "legacy_fixtures")


@pytest.mark.parametrize("filename", ["model_honeybee_ph_1_3_1.hbjson", "model_honeybee_ph_1_12_0.hbjson"])
def test_model_from_legacy_honeybee_ph_version_loads_and_round_trips(filename):
    with open(os.path.join(FIXTURE_DIR, filename)) as f:
        legacy = json.load(f)

    model = Model.from_dict(legacy)
    room_ph = model.rooms[0].properties.ph
    assert len(room_ph.spaces) == 1
    assert room_ph.ph_bldg_segment.mech_room_temp == 20.0
    assert room_ph.ph_bldg_segment.phi_certification.phpp_version == 9
    assert model.properties.ph.team.identifier  # -- no 'team' in the file: a default team, not a blank one

    # -- Re-exported in the current shape, it loads again unchanged
    d = model.to_dict()
    assert Model.from_dict(d).to_dict() == d


@pytest.mark.parametrize("filename", ["model_honeybee_ph_1_3_1.hbjson", "model_honeybee_ph_1_12_0.hbjson"])
def test_model_from_legacy_honeybee_ph_version_generates_valid_identifiers(filename):
    with open(os.path.join(FIXTURE_DIR, filename)) as f:
        legacy = json.load(f)

    model = Model.from_dict(legacy)
    team = model.properties.ph.team
    seg = model.rooms[0].properties.ph.ph_bldg_segment
    for obj in (
        team,
        team.customer,
        team.building,
        team.owner,
        team.designer,
        seg,
        seg.phius_certification,
        seg.phi_certification,
        seg.set_points,
        seg.summer_ventilation,
    ):
        assert obj.identifier
        assert obj.identifier != "None"
        assert obj.display_name
        assert obj.display_name != "None"
