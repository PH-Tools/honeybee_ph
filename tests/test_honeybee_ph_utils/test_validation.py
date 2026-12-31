# -*- coding: utf-8 -*-
# -*- Python Version: 3.10 -*-

"""Tests for honeybee_ph_utils.validation helpers."""

import pytest

from honeybee_ph_utils.validation import (
    is_finite_real,
    is_int,
    is_text,
    require_bool,
    require_dict,
    require_finite_float,
    require_int,
    require_text,
)


@pytest.mark.parametrize("value", [0, 1, -5, 0.0, 1.5, -3.14])
def test_is_finite_real_accepts_finite_numbers(value):
    assert is_finite_real(value) is True


@pytest.mark.parametrize(
    "value", [True, False, None, "1.0", [1.0], {}, float("nan"), float("inf"), float("-inf"), 10**400, -(10**400)]
)
def test_is_finite_real_rejects_invalid_values(value):
    assert is_finite_real(value) is False


@pytest.mark.parametrize("value", [0, 1, -42, 2026])
def test_is_int_accepts_integers(value):
    assert is_int(value) is True


@pytest.mark.parametrize("value", [True, False, 1.0, 1.5, None, "1", [1], {}])
def test_is_int_rejects_non_integers_and_booleans(value):
    assert is_int(value) is False


def test_is_text():
    assert is_text("") is True
    assert is_text("hello") is True
    for bad in (None, 123, True, [], {}):
        assert is_text(bad) is False


def test_require_helpers_return_validated_values():
    assert require_dict({"a": 1}, "d") == {"a": 1}
    assert require_bool(True, "flag") is True
    assert require_bool(False, "flag") is False
    assert require_int(7, "count") == 7
    assert require_finite_float(2, "factor") == 2.0
    assert isinstance(require_finite_float(2, "factor"), float)
    assert require_finite_float(None, "factor", allow_none=True) is None
    assert require_text("abc", "name") == "abc"
    assert require_text(None, "name", allow_none=True) is None


def test_require_helpers_raise_value_error_naming_field():
    with pytest.raises(ValueError, match="d"):
        require_dict([], "d")
    with pytest.raises(ValueError, match="flag"):
        require_bool("false", "flag")
    with pytest.raises(ValueError, match="count"):
        require_int(True, "count")
    with pytest.raises(ValueError, match="factor"):
        require_finite_float(float("nan"), "factor")
    with pytest.raises(ValueError, match="factor"):
        require_finite_float(None, "factor")
    with pytest.raises(ValueError, match="name"):
        require_text(123, "name")
    with pytest.raises(ValueError, match="name"):
        require_text(None, "name")
