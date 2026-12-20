# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Energy conversion factor (CO2, Source) functions"""

try:
    from typing import Dict, Generator, List, Optional, Union
except ImportError:
    pass  # IronPython 2.7

from honeybee_ph import _base


class FuelNotAllowedError(Exception):
    """Raised when a fuel type is not in the allowed list for a factor collection.

    Attributes:
        msg (str): Human-readable error message.
    """

    def __init__(self, _fuel_type_input):
        self.msg = "Error: Fuel type: '{}' not allowed.".format(_fuel_type_input)
        super(FuelNotAllowedError, self).__init__(self.msg)


def clean_input(input):
    # type: (Optional[str]) -> Optional[str]
    """Returns a clean/standardized string with no spaces, all upper-case"""
    if input is None:
        return None
    return str(input).lstrip().rstrip().replace(" ", "_").upper()


def build_factors_from_library(_factor_dict):
    # type: (Dict[str, Dict[str, Union[float, str]]]) -> List[Factor]
    """Returns a list of factors based on an input data dict from the library."""

    factor_list = []
    for item, item_dict in _factor_dict.items():
        new_factor = Factor()

        fuel_name = clean_input(item)
        if fuel_name is None:
            raise ValueError("No fuel name provided.")

        new_factor.fuel_name = fuel_name
        new_factor.value = float(item_dict["value"])
        new_factor.unit = str(item_dict["unit"])
        factor_list.append(new_factor)

    return factor_list


class Factor(_base._Base):
    """A site-to-source or site-to-CO2 energy conversion factor.

    Attributes:
        fuel_name (str): Uppercase fuel identifier (e.g. "NATURAL_GAS").
        value (float): Conversion factor value.
        unit (str): Unit string (e.g. "KWH/KWH" or "G/KWH").
    """

    def __init__(self, fuel_name="", value=0.0, unit=""):
        # type: (str, float, str) -> None
        super(Factor, self).__init__()
        self.fuel_name = clean_input(fuel_name) or ""
        self.value = value
        self.unit = clean_input(unit) or ""

    def to_dict(self):
        # type: () -> dict
        d = {}

        d["fuel_name"] = self.fuel_name
        d["value"] = self.value
        d["units"] = self.unit

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict) -> Factor
        new_obj = cls()
        new_obj.set_base_attrs_from_dict(_input_dict)

        new_obj.fuel_name = _input_dict["fuel_name"]
        new_obj.value = _input_dict["value"]
        new_obj.unit = _input_dict["units"]

        return new_obj

    def __copy__(self):
        # type: () -> Factor
        obj = self.__class__()

        obj.set_base_attrs_from_source(self)
        obj.fuel_name = self.fuel_name
        obj.value = self.value
        obj.unit = self.unit

        return obj

    def duplicate(self):
        # type: () -> Factor
        return self.__copy__()

    def __str__(self):
        return "{}(fuel={}, value={:.02f})".format(self.__class__.__name__, self.fuel_name, float(self.value))

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class FactorCollection(_base._Base):
    """A named collection of energy conversion factors keyed by fuel type.

    Attributes:
        name (str): Collection name (e.g. "Phius 2024 Source Energy").
        factors (List[Factor]): The conversion factors in this collection.
    """

    def __init__(self, _name="", _factors=None):
        # type: (str, List[Factor] | None) -> None
        super(FactorCollection, self).__init__()
        self.name = _name
        if _factors:
            self.factors = _factors
        else:
            self.factors = []

    def add_factor(self, _new_factor):
        # type: (Factor) -> None
        """Add a new factor to the collection. If the factor already exists, update it."""

        for i, exg_factor in enumerate(self.factors):
            if exg_factor.fuel_name == _new_factor.fuel_name:
                self.factors[i] = _new_factor
                return None
        self.factors.append(_new_factor)
        return None

    def get_factor(self, _fuel_name):
        # type: (str) -> Factor
        """Get a factor by fuel name."""
        for factor in self.factors:
            if factor.fuel_name == _fuel_name:
                return factor
        raise ValueError("No factor found for fuel: '{}'".format(_fuel_name))

    def validate_fuel_types(self, _allowed_fuels):
        for factor in self.factors:
            if factor.fuel_name not in _allowed_fuels:
                raise FuelNotAllowedError(factor.fuel_name)

    def to_dict(self):
        # type: () -> dict
        d = {}

        d["factors"] = []
        for factor in self.factors:
            d["factors"].append(factor.to_dict())

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict) -> FactorCollection
        new_obj = cls()
        new_obj.set_base_attrs_from_dict(_input_dict)

        for factor_dict in _input_dict.get("factors") or []:
            new_obj.factors.append(Factor.from_dict(factor_dict))

        return new_obj

    def __copy__(self):
        # type: () -> FactorCollection
        obj = self.__class__()

        obj.set_base_attrs_from_source(self)
        obj.name = self.name
        obj.factors = [f.duplicate() for f in self.factors]

        return obj

    def duplicate(self):
        # type: () -> FactorCollection
        return self.__copy__()

    def __iter__(self):
        # type: () -> Generator[Factor, None, None]
        for factor in self.factors:
            yield factor

    def __str__(self):
        return "{}(name={}, {} fuel factors)".format(self.__class__.__name__, self.name, len(self.factors))

    def ToString(self):
        return str(self)
