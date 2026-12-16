import json

import pytest

from honeybee_phhvac.renewable_devices import (
    PhPhotovoltaicDevice,
    PhRenewableEnergyDevice,
    PhRenewableEnergyDeviceBuilder,
)


def test_base_class():
    sys = PhRenewableEnergyDevice()
    assert sys.ToString()


def test_duplicate_base_class_raises_NotImplementedError():
    with pytest.raises(NotImplementedError):
        sys = PhRenewableEnergyDevice()
        sys.duplicate()


# -----------------------------------------------------------------------------


def test_dict_roundtrip_PhPhotovoltaicDevice():
    s1 = PhPhotovoltaicDevice()
    s1.array_size = 100
    s1.photovoltaic_renewable_energy = 50
    s1.utilization_factor = 0.5
    d = s1.to_dict()

    s2 = PhPhotovoltaicDevice.from_dict(d)
    assert s2.to_dict() == d

    # -- add user data
    s2.user_data["test_key"] = "test_value"
    assert "test_key" in s2.user_data
    assert "test_key" not in s1.user_data
    assert s1.to_dict() != s2.to_dict()


def test_duplicate_PhPhotovoltaicDevice():
    s1 = PhPhotovoltaicDevice()
    s1.utilization_factor = 0.5
    s1.array_size = 1234
    s1.display_name = "A Test"
    s2 = s1.duplicate()
    assert s1.to_dict() == s2.to_dict()
    assert s1.display_name == s2.display_name
    assert id(s1) != id(s2)


# -----------------------------------------------------------------------------


def test_device_builder_PhPhotovoltaicDevice():
    s1 = PhPhotovoltaicDevice()
    s1.array_size = 100
    s1.photovoltaic_renewable_energy = 50
    s1.utilization_factor = 0.5
    d1 = s1.to_dict()
    s2 = PhRenewableEnergyDeviceBuilder.from_dict(d1)
    assert s1.to_dict() == s2.to_dict()


# -----------------------------------------------------------------------------
# -- Location and utilization choices

CHOICE_KEYS = ("location_type", "onsite_utilization_type", "offsite_utilization_type")


def _legacy_photovoltaic_dict():
    """Return a device dict as written before the location and utilization choices existed."""
    return {
        "identifier": "pv_legacy",
        "display_name": "Legacy Array",
        "user_data": {},
        "device_typename": "PhPhotovoltaicDevice",
        "percent_coverage": 1.0,
        "photovoltaic_renewable_energy": 50,
        "array_size": 100,
        "utilization_factor": 0.5,
    }


def test_photovoltaic_choices_default_to_none_and_roundtrip():
    d = PhPhotovoltaicDevice().to_dict()
    assert [d[key] for key in CHOICE_KEYS] == [None, None, None]

    s2 = PhPhotovoltaicDevice.from_dict(d)
    assert s2.to_dict() == d


def test_photovoltaic_choices_roundtrip_when_set():
    s1 = PhPhotovoltaicDevice()
    s1.location_type = 2
    s1.onsite_utilization_type = 1
    s1.offsite_utilization_type = 3
    d = s1.to_dict()
    assert [d[key] for key in CHOICE_KEYS] == [2, 1, 3]

    s2 = PhPhotovoltaicDevice.from_dict(json.loads(json.dumps(d)))
    assert [getattr(s2, key) for key in CHOICE_KEYS] == [2, 1, 3]


@pytest.mark.parametrize("from_dict", [PhPhotovoltaicDevice.from_dict, PhRenewableEnergyDeviceBuilder.from_dict])
def test_legacy_photovoltaic_dict_reads_choices_as_none(from_dict):
    device = from_dict(_legacy_photovoltaic_dict())
    assert [getattr(device, key) for key in CHOICE_KEYS] == [None, None, None]
    assert device.array_size == 100
    assert device.utilization_factor == 0.5


def test_duplicate_copies_photovoltaic_choices():
    s1 = PhPhotovoltaicDevice()
    s1.location_type = 2
    s1.onsite_utilization_type = 1
    s1.offsite_utilization_type = 3
    s2 = s1.duplicate()
    assert [getattr(s2, key) for key in CHOICE_KEYS] == [2, 1, 3]
