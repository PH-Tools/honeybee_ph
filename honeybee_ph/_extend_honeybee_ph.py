# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""This is called during __init__ and extends the base honeybee class Properties with a new ._ph slot"""

from honeybee.model import Model
from honeybee.properties import (
    ApertureProperties,
    DoorProperties,
    FaceProperties,
    ModelProperties,
    RoomProperties,
    ShadeProperties,
)

from honeybee_ph_utils.format_version import check_model_format_version

from .properties.aperture import AperturePhProperties
from .properties.door import DoorPhProperties
from .properties.face import FacePhProperties
from .properties.model import (
    ModelPhProperties,
    _begin_fresh_model_load,
    _bind_fresh_model_host,
    _end_fresh_model_load,
)
from .properties.room import RoomPhProperties
from .properties.shade import ShadePhProperties
from .properties.space import SpacePhProperties, SpaceProperties

# Step 1)
# set a private ._ph attribute on each relevant HB-Core Property class to None

setattr(ModelProperties, "_ph", None)
setattr(RoomProperties, "_ph", None)
setattr(FaceProperties, "_ph", None)
setattr(ApertureProperties, "_ph", None)
setattr(DoorProperties, "_ph", None)
setattr(SpaceProperties, "_ph", None)
setattr(ShadeProperties, "_ph", None)

# Step 2)
# create methods to define the public .ph property instances on each obj.properties container


def model_ph_properties(self):
    if self._ph is None:
        self._ph = ModelPhProperties(self.host)
    return self._ph


def room_ph_properties(self):
    if self._ph is None:
        self._ph = RoomPhProperties(self.host)
    return self._ph


def face_ph_properties(self):
    if self._ph is None:
        self._ph = FacePhProperties(self.host)
    return self._ph


def aperture_ph_properties(self):
    if self._ph is None:
        self._ph = AperturePhProperties(self.host)
    return self._ph


def door_ph_properties(self):
    if self._ph is None:
        self._ph = DoorPhProperties(self.host)
    return self._ph


def space_ph_properties(self):
    if self._ph is None:
        self._ph = SpacePhProperties(self.host)
    return self._ph


def shade_ph_properties(self):
    if self._ph is None:
        self._ph = ShadePhProperties(self.host)
    return self._ph


# Step 3)
# add public .ph property methods to the Properties classes
setattr(ModelProperties, "ph", property(model_ph_properties))
setattr(RoomProperties, "ph", property(room_ph_properties))
setattr(FaceProperties, "ph", property(face_ph_properties))
setattr(ApertureProperties, "ph", property(aperture_ph_properties))
setattr(DoorProperties, "ph", property(door_ph_properties))
setattr(SpaceProperties, "ph", property(space_ph_properties))
setattr(ShadeProperties, "ph", property(shade_ph_properties))


# Step 4)
# Check the file format before any extension reads its part of an HB Model dict. Honeybee applies the
# extensions in name order, so 'energy' reads PH data on loads and constructions before 'ph' is reached,
# and a file in a newer format could fail there first, with an error that does not say what to do.
def _check_format_first(apply_properties):
    # -- The original is held in a closure: a module global would point at the wrapper itself after a reload.
    def apply_properties_from_dict(self, data):
        # type: (ModelProperties, dict) -> None
        """Apply extension properties from a Model dictionary, once its Honeybee-PH file format is known to be readable."""
        check_model_format_version(data)
        _bind_fresh_model_host(self.host, data)
        apply_properties(self, data)

    return apply_properties_from_dict


setattr(ModelProperties, "apply_properties_from_dict", _check_format_first(ModelProperties.apply_properties_from_dict))


# Step 5)
# Track when Model.from_dict(data) is constructing a fresh Model from 'data' so
# ModelPhProperties.apply_properties_from_dict can allow legacy files with duplicate
# geometry identifiers on fresh load while rejecting ambiguous identifiers on direct
# in-place application to an existing Model.
def _track_fresh_model_load(raw_from_dict):
    orig_func = raw_from_dict.__func__
    if getattr(orig_func, "_hbph_tracks_fresh_load", False):
        return raw_from_dict

    def from_dict(cls, data, *args, **kwargs):
        token = _begin_fresh_model_load(data)
        try:
            return orig_func(cls, data, *args, **kwargs)
        finally:
            _end_fresh_model_load(token)

    from_dict.__name__ = orig_func.__name__
    from_dict.__doc__ = orig_func.__doc__
    from_dict._hbph_tracks_fresh_load = True  # type: ignore
    return classmethod(from_dict)


setattr(Model, "from_dict", _track_fresh_model_load(Model.__dict__["from_dict"]))
