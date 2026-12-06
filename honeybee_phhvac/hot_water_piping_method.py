# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Honeybee-PH-HVAC: Hot Water Piping Calculation Methods.

A Hot Water System may carry one piping calculation method object. Each object
holds only the inputs its method takes, and exposes its WUFI-Passive method
number as a read-only ``calc_method``:

    1: PhHwPipingMethodIndividualPipes (Simplified Individual Pipes)
    2: PhHwPipingMethodSimplifiedCalculator (Simplified hot water piping calculator)
    3: PhHwPipingMethodCalculator, basis "unit" (Hot water piping calculator, unit method)
    4: PhHwPipingMethodCalculator, basis "floor" (Hot water piping calculator, floor method)

Every diameter is the nominal pipe size in millimeters, as on the drawn pipe segments.
"""

import math
import numbers

try:
    from typing import Any, Dict, Optional, Type, Union
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee_ph_utils import enumerables
except ImportError as e:
    raise ImportError("Failed to import honeybee_ph_utils", e)

try:
    from honeybee_phhvac.hot_water_piping import PhHvacPipeMaterial
except ImportError as e:
    raise ImportError("Failed to import honeybee_phhvac", e)


def _get(_input_dict, _key, _default):
    # type: (Dict[str, Any], str, Any) -> Any
    """Return the dict value, or the default when the key is absent or null."""
    value = _input_dict.get(_key, None)
    return _default if value is None else value


def _finite_float(_value):
    # type: (Any) -> float
    """Return the value as a float, raising ValueError if it is NaN or infinite."""
    value = float(_value)
    if math.isnan(value) or math.isinf(value):
        raise ValueError("Error: expected a finite number. Got: {}".format(_value))
    return value


def _strict_bool(_value):
    # type: (Any) -> bool
    """Return a bool from a bool, 0/1, or "true"/"false"; raise ValueError otherwise."""
    if isinstance(_value, bool):
        return _value
    if str(_value).strip().lower() in ("true", "1"):
        return True
    if str(_value).strip().lower() in ("false", "0"):
        return False
    raise ValueError("Error: expected a boolean. Got: {!r}".format(_value))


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


def _enum(_enum_type, _value):
    # type: (Type[enumerables.CustomEnum], Union[str, int]) -> Any
    """Build a CustomEnum from a name or a whole-number code in 1..len(allowed).

    CustomEnum alone maps 0 and negative numbers to the end of its list, and
    truncates fractions and bools with int().
    """
    number = _exact_int(_value)
    if number is None:
        if not hasattr(_value, "strip"):
            # -- Not a whole number and not a string: a fraction, bool, None, ...
            raise enumerables.ValueNotAllowedError(_value, _enum_type())
        # -- A string that is not a whole number: CustomEnum matches it as a name or raises.
        return _enum_type(_value)
    if not 1 <= number <= len(_enum_type.allowed):
        raise enumerables.ValueNotAllowedError(_value, _enum_type())
    return _enum_type(number)


def _length(_value):
    # type: (Any) -> float
    """Return a finite, non-negative length."""
    value = _finite_float(_value)
    if value < 0:
        raise ValueError("Error: expected a non-negative length. Got: {}".format(_value))
    return value


def _diameter(_value):
    # type: (Any) -> float
    """Return a finite, positive nominal diameter."""
    value = _finite_float(_value)
    if value <= 0:
        raise ValueError("Error: expected a positive diameter. Got: {}".format(_value))
    return value


class UnknownPhHwPipingMethodError(Exception):
    def __init__(self, _valid, _received):
        self.msg = 'Error: Unknown hot water piping method "{}". Valid: {}'.format(_received, sorted(_valid))
        super(UnknownPhHwPipingMethodError, self).__init__(self.msg)


class PhHwFixtureEffectiveness(enumerables.CustomEnum):
    """Enumeration of hot water fixture effectiveness selections.

    Values:
        1-STANDARD_FLOW: Standard-flow fixtures.
        2-LOW_FLOW: Low-flow (EPA WaterSense) fixtures (default).
        3-USER_DEFINED: The number given by ``fixture_effectiveness_value``.
    """

    allowed = [
        "1-STANDARD_FLOW",
        "2-LOW_FLOW",
        "3-USER_DEFINED",
    ]

    def __init__(self, _value=2):
        # type: (Union[str, int]) -> None
        super(PhHwFixtureEffectiveness, self).__init__(_value)


class PhHwUnitsOrFloors(enumerables.CustomEnum):
    """Enumeration of the 'Count of units or floors' selection.

    Values:
        1-PH_CASE: Use the PH case setting.
        2-USER_DEFINED: Each drawn Pipe Trunk carries its own count (default).
    """

    allowed = [
        "1-PH_CASE",
        "2-USER_DEFINED",
    ]

    def __init__(self, _value=2):
        # type: (Union[str, int]) -> None
        super(PhHwUnitsOrFloors, self).__init__(_value)


class _PhHwPipingMethodBase(object):
    """Shared behavior for the hot water piping calculation method objects."""

    @property
    def calc_method(self):
        # type: () -> int
        """The WUFI-Passive piping calculation method number (1-4)."""
        raise NotImplementedError()

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}
        d["type"] = self.__class__.__name__
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> _PhHwPipingMethodBase
        raise NotImplementedError()

    def duplicate(self):
        # type: () -> _PhHwPipingMethodBase
        return self.__class__.from_dict(self.to_dict())

    def __copy__(self):
        # type: () -> _PhHwPipingMethodBase
        return self.duplicate()

    def __eq__(self, other):
        # type: (Any) -> bool
        if not isinstance(other, _PhHwPipingMethodBase):
            return False
        return self.to_dict() == other.to_dict()

    def __ne__(self, other):
        # type: (Any) -> bool
        return not self.__eq__(other)

    __hash__ = None  # type: ignore  # mutable: compared by value, never hashed

    def __str__(self):
        return "{}(calc_method={})".format(self.__class__.__name__, self.calc_method)

    def __repr__(self):
        return "{}({})".format(
            self.__class__.__name__,
            ", ".join("{}={!r}".format(k, v) for k, v in sorted(self.to_dict().items()) if k != "type"),
        )

    def ToString(self):
        return self.__repr__()


class PhHwPipingMethodIndividualPipes(_PhHwPipingMethodBase):
    """Simplified Individual Pipes (WUFI-Passive method 1).

    Attributes:
        length_m (Optional[float]): The source-to-fixture pipe length (m). When None, the
            length is derived downstream from the drawn piping. Default: None.
        pipe_diameter_mm (Optional[float]): The nominal pipe diameter (mm). When None, the
            diameter is derived downstream from the drawn piping. Default: None.
    """

    def __init__(self, _length_m=None, _pipe_diameter_mm=None):
        # type: (Optional[float], Optional[float]) -> None
        self.length_m = _length_m
        self.pipe_diameter_mm = _pipe_diameter_mm

    @property
    def length_m(self):
        # type: () -> Optional[float]
        """The source-to-fixture pipe length (m), or None to derive it from the drawn piping."""
        return self._length_m

    @length_m.setter
    def length_m(self, _value):
        # type: (Optional[float]) -> None
        self._length_m = None if _value is None else _length(_value)

    @property
    def pipe_diameter_mm(self):
        # type: () -> Optional[float]
        """The nominal pipe diameter (mm), or None to derive it from the drawn piping."""
        return self._pipe_diameter_mm

    @pipe_diameter_mm.setter
    def pipe_diameter_mm(self, _value):
        # type: (Optional[float]) -> None
        self._pipe_diameter_mm = None if _value is None else _diameter(_value)

    @property
    def calc_method(self):
        # type: () -> int
        """The WUFI-Passive piping calculation method number: 1."""
        return 1

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = super(PhHwPipingMethodIndividualPipes, self).to_dict()
        d["length_m"] = self.length_m
        d["pipe_diameter_mm"] = self.pipe_diameter_mm
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHwPipingMethodIndividualPipes
        return cls(
            _input_dict.get("length_m", None),
            _input_dict.get("pipe_diameter_mm", None),
        )


class PhHwPipingMethodSimplifiedCalculator(_PhHwPipingMethodBase):
    """Simplified hot water piping calculator (WUFI-Passive method 2).

    Attributes:
        pipe_material (PhHvacPipeMaterial): The pipe material. Default: 2-COPPER_L.
        pipe_diameter_mm (float): The nominal pipe diameter (mm). Default: 25.4.
        num_bathrooms (int): The number of bathrooms. Default: 1.
    """

    def __init__(self, _pipe_material=2, _pipe_diameter_mm=25.4, _num_bathrooms=1):
        # type: (Union[str, int], float, int) -> None
        self.pipe_material = _enum(PhHvacPipeMaterial, _pipe_material)
        self.pipe_diameter_mm = _pipe_diameter_mm
        self.num_bathrooms = _num_bathrooms

    @property
    def pipe_diameter_mm(self):
        # type: () -> float
        """The nominal pipe diameter (mm)."""
        return self._pipe_diameter_mm

    @pipe_diameter_mm.setter
    def pipe_diameter_mm(self, _value):
        # type: (float) -> None
        self._pipe_diameter_mm = _diameter(_value)

    @property
    def num_bathrooms(self):
        # type: () -> int
        """The number of bathrooms (a non-negative whole number)."""
        return self._num_bathrooms

    @num_bathrooms.setter
    def num_bathrooms(self, _value):
        # type: (int) -> None
        number = _exact_int(_value)
        if number is None or number < 0:
            raise ValueError("Error: num_bathrooms must be a non-negative whole number. Got: {!r}".format(_value))
        self._num_bathrooms = number

    @property
    def calc_method(self):
        # type: () -> int
        """The WUFI-Passive piping calculation method number: 2."""
        return 2

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = super(PhHwPipingMethodSimplifiedCalculator, self).to_dict()
        d["pipe_material"] = self.pipe_material.value
        d["pipe_diameter_mm"] = self.pipe_diameter_mm
        d["num_bathrooms"] = self.num_bathrooms
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHwPipingMethodSimplifiedCalculator
        return cls(
            _get(_input_dict, "pipe_material", 2),
            _get(_input_dict, "pipe_diameter_mm", 25.4),
            _get(_input_dict, "num_bathrooms", 1),
        )


class PhHwPipingMethodCalculator(_PhHwPipingMethodBase):
    """Hot water piping calculator, unit or floor method (WUFI-Passive method 3 or 4).

    Reads the drawn Pipe Trunk / Branch / Fixture tree.

    Attributes:
        basis (str): "unit" (method 3) or "floor" (method 4). Default: "unit".
        fixture_effectiveness (PhHwFixtureEffectiveness): The fixture effectiveness
            selection. Default: 2-LOW_FLOW.
        fixture_effectiveness_value (float): The fixture effectiveness (0 to 1), used
            under 3-USER_DEFINED. Default: 1.0.
        all_pipes_insulated (bool): True if all pipes are insulated. Default: True.
        units_or_floors (PhHwUnitsOrFloors): The 'Count of units or floors' selection.
            Default: 2-USER_DEFINED.
    """

    BASES = ("unit", "floor")

    def __init__(
        self,
        _basis="unit",
        _fixture_effectiveness=2,
        _fixture_effectiveness_value=1.0,
        _all_pipes_insulated=True,
        _units_or_floors=2,
    ):
        # type: (str, Union[str, int], float, bool, Union[str, int]) -> None
        self.basis = _basis
        self.fixture_effectiveness = _enum(PhHwFixtureEffectiveness, _fixture_effectiveness)
        self.fixture_effectiveness_value = _fixture_effectiveness_value
        self.all_pipes_insulated = _strict_bool(_all_pipes_insulated)
        self.units_or_floors = _enum(PhHwUnitsOrFloors, _units_or_floors)

    @property
    def basis(self):
        # type: () -> str
        """The calculator basis: "unit" or "floor"."""
        return self._basis

    @basis.setter
    def basis(self, _value):
        # type: (str) -> None
        value = str(_value).strip().lower()
        if value not in self.BASES:
            raise ValueError('Error: basis must be one of {}. Got: "{}"'.format(self.BASES, _value))
        self._basis = value

    @property
    def fixture_effectiveness_value(self):
        # type: () -> float
        """The fixture effectiveness (0 to 1), used under 3-USER_DEFINED."""
        return self._fixture_effectiveness_value

    @fixture_effectiveness_value.setter
    def fixture_effectiveness_value(self, _value):
        # type: (float) -> None
        value = float(_value)
        if not 0.0 <= value <= 1.0:
            raise ValueError("Error: fixture_effectiveness_value must be between 0 and 1. Got: {}".format(_value))
        self._fixture_effectiveness_value = value

    @property
    def calc_method(self):
        # type: () -> int
        """The WUFI-Passive piping calculation method number: 3 (unit) or 4 (floor)."""
        return 3 if self.basis == "unit" else 4

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = super(PhHwPipingMethodCalculator, self).to_dict()
        d["basis"] = self.basis
        d["fixture_effectiveness"] = self.fixture_effectiveness.value
        d["fixture_effectiveness_value"] = self.fixture_effectiveness_value
        d["all_pipes_insulated"] = self.all_pipes_insulated
        d["units_or_floors"] = self.units_or_floors.value
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHwPipingMethodCalculator
        return cls(
            _get(_input_dict, "basis", "unit"),
            _get(_input_dict, "fixture_effectiveness", 2),
            _get(_input_dict, "fixture_effectiveness_value", 1.0),
            _get(_input_dict, "all_pipes_insulated", True),
            _get(_input_dict, "units_or_floors", 2),
        )


class PhHwPipingMethodBuilder(object):
    """Factory for hot water piping calculation method objects.

    Attributes:
        methods (Dict[str, type]): Mapping of the serialized ``type`` name to its class.
    """

    methods = {
        "PhHwPipingMethodIndividualPipes": PhHwPipingMethodIndividualPipes,
        "PhHwPipingMethodSimplifiedCalculator": PhHwPipingMethodSimplifiedCalculator,
        "PhHwPipingMethodCalculator": PhHwPipingMethodCalculator,
    }

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> _PhHwPipingMethodBase
        """Build the method object named by the dict's ``type`` key."""
        method_type = _input_dict.get("type")
        if method_type not in cls.methods:
            raise UnknownPhHwPipingMethodError(cls.methods.keys(), method_type)
        return cls.methods[method_type].from_dict(_input_dict)

    @classmethod
    def from_calc_method(cls, _calc_method):
        # type: (int) -> _PhHwPipingMethodBase
        """Build a default method object for a WUFI-Passive method number (1-4)."""
        number = _exact_int(_calc_method)
        if number == 1:
            return PhHwPipingMethodIndividualPipes()
        elif number == 2:
            return PhHwPipingMethodSimplifiedCalculator()
        elif number == 3:
            return PhHwPipingMethodCalculator("unit")
        elif number == 4:
            return PhHwPipingMethodCalculator("floor")
        raise UnknownPhHwPipingMethodError([1, 2, 3, 4], _calc_method)

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)
