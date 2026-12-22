# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""A simplified custom Enum class since IronPython doesn't have an enum."""

import math
import numbers

try:
    from typing import Any, List, Optional, Tuple, Union
except ImportError:
    pass  # IronPython

from honeybee_ph_utils.read_only import Freezable


def _exact_int(_value):
    # type: (Any) -> Optional[int]
    """Return a whole number as an int, or None if the value is not one.

    Accepts integers, integral floats, and strings int() parses exactly ("3", "+0").
    Bools, fractions, non-finite floats and other strings return None. Never rounds.
    """
    if isinstance(_value, bool):
        return None
    if isinstance(_value, numbers.Integral):
        return int(_value)
    if isinstance(_value, float):
        if math.isnan(_value) or math.isinf(_value) or not _value.is_integer():
            return None
        return int(_value)
    try:
        return int(_value.strip())
    except (AttributeError, TypeError, ValueError):
        return None


class ValueNotAllowedError(Exception):
    """Error raised when a value is not in the allowed list of a CustomEnum.

    Attributes:
        message (str): Human-readable error message showing the invalid
            value and the allowed options.
    """

    def __init__(self, _in, _enum):
        valid_values = _enum.valid_allowed if hasattr(_enum, "valid_allowed") else _enum.allowed
        self.message = "Value: {} not allowed for enum {}.\nValid input: {} ".format(
            str(_in), _enum.__class__.__name__, valid_values
        )
        super(ValueNotAllowedError, self).__init__(self.message)


class CustomEnum(Freezable):
    """A simplified custom Enum class since IronPython doesn't have an enum.

    Subclass this and set ``allowed`` to a tuple of uppercase string values.
    Values can be set by name or by 1-based integer index.

    Attributes:
        allowed (Tuple[str, ...]): Class-level tuple of permitted string values.
        index_offset (int): Offset applied when converting integer input
            to a list index. Default: -1 (1-based indexing).

    Example usage:
    ```python
    class PhFoundationType(enumerables.CustomEnum):
        allowed = (
            "1-HEATED_BASEMENT",
            "2-UNHEATED_BASEMENT",
            "3-SLAB_ON_GRADE",
            "4-VENTED_CRAWLSPACE",
            "5-NONE",
        )

        def __init__(self, _value=1):
            # type: (Union[str, int]) -> None
            super(PhFoundationType, self).__init__(_value)

    new_foundation_type = PhFoundationType("1-HEATED_BASEMENT")
    ```
    """

    allowed = ()  # type: Tuple[str, ...]
    _placeholders = ()  # type: Tuple[str, ...]

    def __init__(self, _value="", _index_offset=-1):
        # type: (Union[str, int], int) -> None

        # Standard offset is 1 since most listings start at 1 (but not all)
        self.index_offset = _index_offset

        self._value = ""
        self.value = _value

    @property
    def allowed_upper(self):
        # type: () -> list[str]
        """Uppercase versions of all allowed values."""
        return [_.upper() for _ in self.allowed]

    @property
    def _placeholders_upper(self):
        # type: () -> Tuple[str, ...]
        return tuple(_.upper() for _ in self._placeholders)

    @property
    def valid_allowed(self):
        # type: () -> List[str]
        """Allowed values excluding any reserved index-padding placeholders."""
        placeholders = self._placeholders_upper
        if not placeholders:
            return list(self.allowed)
        return [_ for _ in self.allowed if _.upper() not in placeholders]

    @property
    def value(self):
        # type: () -> str
        """The current enum value as an uppercase string."""
        return str(self._value)

    @value.setter
    def value(self, _in):
        # type: (Union[str, int]) -> None
        """Allows the user to set the .value as one of the allowed values. If an
        integer is passed in, will attempt to find the corresponding value from the
        allowed-values list (1-based, ie: user-input '1' -> self.allowed.index(0) ).

        Only whole numbers that land on a non-placeholder entry inside the list
        are accepted. Bools, fractions, placeholder entries, and numbers outside
        the list (including 0 and negatives with the default offset) raise
        ValueNotAllowedError without mutating the current value.
        """
        placeholders = self._placeholders_upper
        candidate = str(_in).upper()
        if candidate in self.allowed_upper:
            if candidate in placeholders:
                raise ValueNotAllowedError(_in, self)
            self._value = candidate
            return

        number = _exact_int(_in)
        if number is None:
            raise ValueNotAllowedError(_in, self)

        # -- Bounds-check: a negative index would silently read from the end of the list.
        index = number + self.index_offset
        if not 0 <= index < len(self.allowed_upper):
            raise ValueNotAllowedError(_in, self)

        candidate = self.allowed_upper[index]
        if candidate in placeholders:
            raise ValueNotAllowedError(_in, self)
        self._value = candidate

    @property
    def number(self):
        # type: () -> int
        """Returns the index pos of self.value (usually 1-based)"""
        return self.allowed_upper.index(self.value) - self.index_offset

    def __str__(self):
        return "{}(_value={} [number={}])".format(self.__class__.__name__, self.value, self.number)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)

    def to_dict(self):
        # type: () -> dict[str, Any]
        d = {}
        d["value"] = self.value
        return d

    @classmethod
    def from_dict(cls, _dict):
        # type: (dict[str, Any]) -> CustomEnum
        obj = cls(_dict.get("value", 1))
        return obj

    def __eq__(self, other):
        # type: (CustomEnum) -> bool
        return self.value == other.value and self.__class__ == other.__class__

    def __hash__(self):
        # type: () -> int
        return hash(self.value) + hash(self.__class__)
