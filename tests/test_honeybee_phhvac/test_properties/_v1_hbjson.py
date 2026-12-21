# -*- coding: utf-8 -*-
"""Rewrite a v2 HB Model dict the way v1 wrote it, for the shared-collections reader tests."""

import copy


def as_v1(data):
    """A full system (or list of devices) on every HB Room, nothing at the Model, no 'registry_version'."""
    hvac = data["properties"]["ph_hvac"]
    hvac.pop("registry_version")
    for category in ("ventilation_system", "hot_water_system"):
        definitions = dict((d["identifier"], d) for d in hvac.pop(category + "s"))
        for rm in data["rooms"]:
            rm_hvac = rm["properties"]["ph_hvac"]
            key = rm_hvac.pop(category + "_id")
            rm_hvac[category] = copy.deepcopy(definitions[key]) if key else None
    definitions = dict((d["identifier"], d) for d in hvac.pop("renewable_devices"))
    for rm in data["rooms"]:
        rm_hvac = rm["properties"]["ph_hvac"]
        rm_hvac["renewable_devices"] = [copy.deepcopy(definitions[k]) for k in rm_hvac.pop("renewable_device_ids")]
    return data
