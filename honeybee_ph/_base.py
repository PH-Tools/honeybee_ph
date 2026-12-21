# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Base class for Honeybee-PH Objects with some generic methods and attributes."""

import uuid
from copy import copy

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee_ph_utils.read_only import Freezable
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


class _Base(Freezable):
    """Base class for all Honeybee-PH model objects.

    Provides a unique identifier, user-facing display name, and a user_data
    dictionary for arbitrary metadata. All PH model classes inherit from this.

    Attributes:
        user_data (Dict): Arbitrary user-supplied metadata dictionary.
    """

    def __init__(self):
        self._identifier = uuid.uuid4()
        self.user_data = {}
        self._display_name = self.identifier

    @property
    def identifier(self):
        # type: () -> str
        """The globally unique identifier string for this object."""
        return str(self._identifier)

    @identifier.setter
    def identifier(self, _in):
        self._identifier = _in

    @property
    def display_name(self):
        # type: () -> str
        """User-facing name for this object, without character restrictions.

        If not set, defaults to the identifier.
        """
        return self._display_name

    @display_name.setter
    def display_name(self, value):
        try:
            self._display_name = str(value)
        except UnicodeEncodeError:  # Python 2 machine lacking the character set
            self._display_name = value  # keep it as unicode

    @property
    def identifier_short(self):
        # type: () -> str
        """The first segment of the identifier (before the first hyphen)."""
        return str(self.identifier).split("-")[0]

    def set_base_attrs_from_source(self, _source):
        # type: (_Base) -> _Base
        """Copy identifier, user_data, and display_name from another _Base instance.

        Arguments:
        ----------
            * _source (_Base): The source object to copy base attributes from.

        Returns:
        --------
            * _Base: This object (self), with base attributes updated.
        """
        self._identifier = _source._identifier
        self.user_data = copy(_source.user_data)
        self._display_name = _source._display_name
        return self

    def set_base_attrs_from_dict(self, _input_dict, display_name_key="display_name"):
        # type: (Dict[str, Any], Optional[str]) -> _Base
        """Restore identifier, display_name, and shallow-copied user_data from a dict.

        Preserves existing identifier and display_name defaults when keys are omitted
        or None while keeping explicit empty strings. When display_name still matches
        the initial identifier and the display_name key is omitted or None,
        display_name tracks the restored identifier.

        Arguments:
        ----------
            * _input_dict (Dict[str, Any]): Source dictionary to restore base attributes from.
            * display_name_key (Optional[str]): Dictionary key for display_name. Pass a
                custom key such as "name", or None to skip restoring display_name.
                Default: "display_name".

        Returns:
        --------
            * _Base: This object (self), with base attributes updated.
        """
        user_data = _input_dict.get("user_data")
        if user_data is None:
            next_user_data = {}
        elif isinstance(user_data, dict):
            next_user_data = copy(user_data)
        else:
            raise ValueError(
                "Expected dict or None for 'user_data'. Got: {!r} ({}).".format(user_data, type(user_data).__name__)
            )

        display_name_tracks_identifier = display_name_key is not None and self._display_name == self.identifier

        identifier = _input_dict.get("identifier")
        if identifier is not None:
            self.identifier = identifier

        self.user_data = next_user_data

        if display_name_key is not None:
            display_name = _input_dict.get(display_name_key)
            if display_name is not None:
                self.display_name = display_name
            elif display_name_tracks_identifier:
                self.display_name = self.identifier

        return self

    def __str__(self):
        return "HBPH_{}: ID-{}".format(self.__class__.__name__, self.identifier_short)

    def ToString(self):
        return str(self)

    def __repr__(self):
        return "{}(identifier={!r}, user_data={!r})".format(
            self.__class__.__name__, self.identifier_short, self.user_data
        )
