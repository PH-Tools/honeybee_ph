# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Shared validation predicates for Honeybee-PH data models."""

import math
from numbers import Integral, Real

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # IronPython 2.7

try:
    _TEXT_TYPES = (basestring,)  # type: ignore # noqa: F821
except NameError:
    _TEXT_TYPES = (str,)


def is_finite_real(value):
    # type: (Any) -> bool
    """Return True for finite real numbers, excluding booleans."""
    if isinstance(value, bool) or not isinstance(value, Real):
        return False
    try:
        float_val = float(value)
    except OverflowError:
        return False
    return not math.isnan(float_val) and not math.isinf(float_val)


def is_int(value):
    # type: (Any) -> bool
    """Return True for integer values, excluding booleans."""
    return not isinstance(value, bool) and isinstance(value, Integral)


def is_text(value):
    # type: (Any) -> bool
    """Return True for str (and Python 2 / IronPython unicode) values."""
    return isinstance(value, _TEXT_TYPES)


def require_dict(value, field_name):
    # type: (Any, str) -> Dict[str, Any]
    """Validate that value is a dict, or raise ValueError naming field_name."""
    if not isinstance(value, dict):
        raise ValueError("Expected dict for '{}'. Got: {!r} ({}).".format(field_name, value, type(value).__name__))
    return value


def require_bool(value, field_name):
    # type: (Any, str) -> bool
    """Validate that value is a bool, or raise ValueError naming field_name."""
    if not isinstance(value, bool):
        raise ValueError("Expected bool for '{}'. Got: {!r} ({}).".format(field_name, value, type(value).__name__))
    return value


def require_int(value, field_name):
    # type: (Any, str) -> int
    """Validate that value is a non-boolean integer, or raise ValueError naming field_name."""
    if not is_int(value):
        raise ValueError("Expected int for '{}'. Got: {!r} ({}).".format(field_name, value, type(value).__name__))
    return int(value)


def require_finite_float(value, field_name, allow_none=False):
    # type: (Any, str, bool) -> Optional[float]
    """Validate that value is a finite real number (or None when allow_none=True)."""
    if allow_none and value is None:
        return None
    if not is_finite_real(value):
        expected = "finite number or None" if allow_none else "finite number"
        raise ValueError(
            "Expected {} for '{}'. Got: {!r} ({}).".format(expected, field_name, value, type(value).__name__)
        )
    return float(value)


def require_text(value, field_name, allow_none=False):
    # type: (Any, str, bool) -> Optional[str]
    """Validate that value is text (or None when allow_none=True)."""
    if allow_none and value is None:
        return None
    if not is_text(value):
        expected = "string or None" if allow_none else "string"
        raise ValueError(
            "Expected {} for '{}'. Got: {!r} ({}).".format(expected, field_name, value, type(value).__name__)
        )
    return value
