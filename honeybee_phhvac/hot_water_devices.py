# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Honeybee-PH-HVAC: Hot Water Devices."""

from copy import copy, deepcopy

try:
    from typing import Any, Dict, Union
except ImportError:
    pass  # IronPython

try:
    from honeybee_phhvac import _base
except ImportError as e:
    raise ImportError("Failed to import honeybee_phhvac", e)

try:
    from honeybee_ph_utils import enumerables
    from honeybee_ph_utils.identifiers import derived_id
except ImportError as e:
    raise ImportError("Failed to import honeybee_ph_utils", e)


class UnknownPhHvacHotWaterHeaterTypeError(Exception):
    def __init__(self, _heater_types, _received_type):
        self.msg = 'Error: Unknown SHW Heater Type? Got: "{}" but only types: {} are allowed?'.format(
            _received_type, _heater_types
        )
        super(UnknownPhHvacHotWaterHeaterTypeError, self).__init__(self.msg)


# -- Tank ---------------------------------------------------------------------


class PhHvacHotWaterTankType(enumerables.CustomEnum):
    """Enumeration of hot water storage tank types.

    Values:
        0-No storage tank: No storage tank present.
        1-DHW and heating: Tank serves both domestic hot water and heating.
        2-DHW only: Tank serves domestic hot water only.
    """

    allowed = ("0-No storage tank", "1-DHW and heating", "2-DHW only")

    def __init__(self, _value=1, _index_offset=0):
        # type: (Union[str, int], int) -> None
        super(PhHvacHotWaterTankType, self).__init__(_value, _index_offset)


class PhHvacHotWaterTank(_base._PhHVACBase):
    """A Passive House hot water storage tank.

    Attributes:
        display_name (str): User-facing name for the tank.
        quantity (int): Number of identical tanks.
        in_conditioned_space (bool): True if the tank is inside conditioned space.
        solar_connection (bool): True if the tank has a solar thermal connection.
        solar_losses (float): Solar thermal losses (W).
        storage_loss_rate (float): Storage heat loss rate (W/K).
        storage_capacity (float): Tank volume in liters.
        standby_losses (float): Standby heat losses (W/K).
        standby_fraction (float): Fraction of standby losses contributing to heating.
        room_temp (float): Ambient room temperature surrounding the tank (deg-C).
        water_temp (float): Hot water storage temperature (deg-C).
    """

    def __init__(self):
        super(PhHvacHotWaterTank, self).__init__()
        self.display_name = "_unnamed_hw_tank_"  # type: str
        self.quantity = 1  # type: int
        self._tank_type = PhHvacHotWaterTankType("2-DHW only")  # type: enumerables.CustomEnum
        self.in_conditioned_space = True  # type: bool
        self.solar_connection = False  # type: bool
        self.solar_losses = 0.0  # type: float
        self.storage_loss_rate = 0.0  # type: float
        self.storage_capacity = 300  # type: float
        self.standby_losses = 4.0  # type: float
        self.standby_fraction = 0.30  # type: float
        self.room_temp = 20.0  # type: float
        self.water_temp = 60.0  # type: float

    @property
    def tank_type(self):
        # type: () -> str
        """The active tank type value string."""
        return self._tank_type.value

    @tank_type.setter
    def tank_type(self, _in):
        # type: (Union[str, int]) -> None
        self._tank_type = PhHvacHotWaterTankType(_in)

    def __copy__(self):
        # type: () -> PhHvacHotWaterTank
        new_obj = PhHvacHotWaterTank()

        new_obj.display_name = self.display_name
        new_obj.identifier = self.identifier
        new_obj.user_data = deepcopy(self.user_data)
        new_obj.quantity = self.quantity
        new_obj._tank_type = copy(self._tank_type)
        new_obj.in_conditioned_space = self.in_conditioned_space
        new_obj.solar_connection = self.solar_connection
        new_obj.solar_losses = self.solar_losses
        new_obj.storage_loss_rate = self.storage_loss_rate
        new_obj.storage_capacity = self.storage_capacity
        new_obj.standby_losses = self.standby_losses
        new_obj.standby_fraction = self.standby_fraction
        new_obj.room_temp = self.room_temp
        new_obj.water_temp = self.water_temp

        return new_obj

    def duplicate(self):
        # type: () -> PhHvacHotWaterTank
        return self.__copy__()

    def prefixed(self, prefix):
        # type: (str) -> PhHvacHotWaterTank
        """Return an editable copy for a new physical installation, its identifier derived from the prefix."""
        new_obj = self.duplicate()
        new_obj.identifier = derived_id("hot_water_tank", prefix, self.identifier)
        return new_obj

    def to_dict(self, _include_properties=False):
        # type: (bool) -> dict[str, Any]
        d = super(PhHvacHotWaterTank, self).to_dict()
        d["quantity"] = self.quantity
        d["_tank_type"] = self._tank_type.to_dict()
        d["in_conditioned_space"] = self.in_conditioned_space
        d["solar_connection"] = self.solar_connection
        d["solar_losses"] = self.solar_losses
        d["storage_loss_rate"] = self.storage_loss_rate
        d["storage_capacity"] = self.storage_capacity
        d["standby_losses"] = self.standby_losses
        d["standby_fraction"] = self.standby_fraction
        d["room_temp"] = self.room_temp
        d["water_temp"] = self.water_temp

        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict[str, Any]) -> PhHvacHotWaterTank
        obj = cls()

        obj.display_name = _input_dict["display_name"]
        obj.identifier = _input_dict["identifier"]
        obj.user_data = _input_dict["user_data"]
        obj.quantity = _input_dict["quantity"]
        obj._tank_type = PhHvacHotWaterTankType.from_dict(_input_dict["_tank_type"])
        obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        obj.solar_connection = _input_dict["solar_connection"]
        obj.solar_losses = _input_dict["solar_losses"]
        obj.storage_loss_rate = _input_dict["storage_loss_rate"]
        obj.storage_capacity = _input_dict["storage_capacity"]
        obj.standby_losses = _input_dict["standby_losses"]
        obj.standby_fraction = _input_dict["standby_fraction"]
        obj.room_temp = _input_dict["room_temp"]
        obj.water_temp = _input_dict["water_temp"]

        return obj

    def __str__(self):
        return "{}: {} {}".format(self.__class__.__name__, self.tank_type, self.display_name)

    def __repr__(self):
        return "{}: {}".format(self.__class__.__name__, self.display_name)

    def ToString(self):
        return self.__repr__()


# -- Heaters ------------------------------------------------------------------


class PhHvacHotWaterHeater(_base._PhHVACBase):
    """Base class for all PH hot water heater devices.

    Attributes:
        percent_coverage (float): Fraction of hot water demand covered by this heater (0.0-1.0).
        in_conditioned_space (bool): True if the heater is located inside conditioned space.
    """

    def __init__(self):
        super(PhHvacHotWaterHeater, self).__init__()
        self.percent_coverage = 1.0
        self.in_conditioned_space = True

    def __copy__(self):
        # type: () -> PhHvacHotWaterHeater
        return self.duplicate()

    def duplicate(self):
        # type: () -> PhHvacHotWaterHeater
        """Return an editable copy with the same identifier that shares nothing with this heater."""
        return deepcopy(self)

    def prefixed(self, prefix):
        # type: (str) -> PhHvacHotWaterHeater
        """Return an editable copy for a new physical installation, its identifier derived from the prefix."""
        new_obj = self.duplicate()
        new_obj.identifier = derived_id("hot_water_heater", prefix, self.identifier)
        return new_obj

    def to_dict(self, _include_properties=False):
        # type: (bool) -> dict
        d = super(PhHvacHotWaterHeater, self).to_dict()
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeater
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        return new_obj

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class PhHvacHotWaterHeaterElectric(PhHvacHotWaterHeater):
    """An electric resistance hot water heater."""

    def __init__(self):
        super(PhHvacHotWaterHeaterElectric, self).__init__()

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterElectric, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterElectric
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        return new_obj


class PhHvacHotWaterHeaterBoiler(PhHvacHotWaterHeater):
    """A fossil-fuel (gas/oil) boiler hot water heater.

    Attributes:
        fuel (int): Fuel type identifier (1=Gas, 2=Oil).
        condensing (bool): True if the boiler is a condensing type.
        effic_at_30_perc_load (float): Efficiency at 30-percent part-load.
        effic_at_nominal_load (float): Efficiency at nominal (full) load.
        avg_return_temp_at_30_perc_load (float): Average return temperature at 30-percent load (deg-C).
        avg_boiler_temp_at_70_55 (float): Average boiler temperature at 70/55 supply/return (deg-C).
        avg_boiler_temp_at_55_45 (float): Average boiler temperature at 55/45 supply/return (deg-C).
        avg_boiler_temp_at_35_28 (float): Average boiler temperature at 35/28 supply/return (deg-C).
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterBoiler, self).__init__()
        self.fuel = 1  # Gas
        self.condensing = True
        self.effic_at_30_perc_load = 0.98
        self.effic_at_nominal_load = 0.94
        self.avg_return_temp_at_30_perc_load = 30
        self.avg_boiler_temp_at_70_55 = 41
        self.avg_boiler_temp_at_55_45 = 35
        self.avg_boiler_temp_at_35_28 = 24

    def to_dict(self, _include_properties=False):
        # type: (bool) -> dict
        d = super(PhHvacHotWaterHeaterBoiler, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["fuel"] = self.fuel
        d["condensing"] = self.condensing
        d["effic_at_30_perc_load"] = self.effic_at_30_perc_load
        d["effic_at_nominal_load"] = self.effic_at_nominal_load
        d["avg_return_temp_at_30_perc_load"] = self.avg_return_temp_at_30_perc_load
        d["avg_boiler_temp_at_70_55"] = self.avg_boiler_temp_at_70_55
        d["avg_boiler_temp_at_55_45"] = self.avg_boiler_temp_at_55_45
        d["avg_boiler_temp_at_35_28"] = self.avg_boiler_temp_at_35_28
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict) -> PhHvacHotWaterHeaterBoiler
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.fuel = _input_dict["fuel"]
        new_obj.condensing = _input_dict["condensing"]
        new_obj.effic_at_30_perc_load = _input_dict["effic_at_30_perc_load"]
        new_obj.effic_at_nominal_load = _input_dict["effic_at_nominal_load"]
        new_obj.avg_return_temp_at_30_perc_load = _input_dict["avg_return_temp_at_30_perc_load"]
        new_obj.avg_boiler_temp_at_70_55 = _input_dict["avg_boiler_temp_at_70_55"]
        new_obj.avg_boiler_temp_at_55_45 = _input_dict["avg_boiler_temp_at_55_45"]
        new_obj.avg_boiler_temp_at_35_28 = _input_dict["avg_boiler_temp_at_35_28"]
        return new_obj


class PhHvacHotWaterHeaterBoilerWood(PhHvacHotWaterHeater):
    """A wood-fuel (pellet/log) boiler hot water heater.

    Attributes:
        fuel (int): Fuel type identifier (1=Pellet, 2=Log).
        effic_in_basic_cycle (float): Efficiency during the basic heating cycle.
        effic_in_const_operation (float): Efficiency during constant operation.
        avg_frac_heat_released (float): Average fraction of heat released to the space.
        on_off_temp_diff (float): Temperature differential for on/off cycling (deg-C).
    """

    def __init__(self):
        # type: () -> None
        super(PhHvacHotWaterHeaterBoilerWood, self).__init__()
        self.fuel = 1  # Pellet
        self.effic_in_basic_cycle = 0.72
        self.effic_in_const_operation = 0.80
        self.avg_frac_heat_released = 0.5
        self.on_off_temp_diff = 30

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterBoilerWood, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["fuel"] = self.fuel
        d["effic_in_basic_cycle"] = self.effic_in_basic_cycle
        d["effic_in_const_operation"] = self.effic_in_const_operation
        d["avg_frac_heat_released"] = self.avg_frac_heat_released
        d["on_off_temp_diff"] = self.on_off_temp_diff
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterBoilerWood
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.fuel = _input_dict["fuel"]
        new_obj.effic_in_basic_cycle = _input_dict["effic_in_basic_cycle"]
        new_obj.effic_in_const_operation = _input_dict["effic_in_const_operation"]
        new_obj.avg_frac_heat_released = _input_dict["avg_frac_heat_released"]
        new_obj.on_off_temp_diff = _input_dict["on_off_temp_diff"]
        return new_obj


class PhHvacHotWaterHeaterDistrict(PhHvacHotWaterHeater):
    """A district heating hot water heater connection.

    Attributes:
        energy_carrier (int): Energy carrier type identifier.
        solar_fraction (float): Fraction of energy supplied by solar thermal.
        util_fact_heat_transfer (float): Utilization factor for heat transfer.
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterDistrict, self).__init__()
        self.energy_carrier = 1
        self.solar_fraction = 0
        self.util_fact_heat_transfer = 1

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterDistrict, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["energy_carrier"] = self.energy_carrier
        d["solar_fraction"] = self.solar_fraction
        d["util_fact_heat_transfer"] = self.util_fact_heat_transfer
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        new_obj = cls()

        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]

        new_obj.energy_carrier = _input_dict["energy_carrier"]
        new_obj.solar_fraction = _input_dict["solar_fraction"]
        new_obj.util_fact_heat_transfer = _input_dict["util_fact_heat_transfer"]

        return new_obj


class PhHvacHotWaterHeaterHeatPump_Monthly(PhHvacHotWaterHeater):
    """A heat pump hot water heater using monthly COP values at two test points.

    Attributes:
        COP_1 (float): Coefficient of performance at test condition 1.
        ambient_temp_1 (float): Ambient temperature for test condition 1 (deg-C).
        COP_2 (float): Coefficient of performance at test condition 2.
        ambient_temp_2 (float): Ambient temperature for test condition 2 (deg-C).
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterHeatPump_Monthly, self).__init__()
        self.COP_1 = 2.5
        self.ambient_temp_1 = -8.333  # =17F
        self.COP_2 = 2.5
        self.ambient_temp_2 = 8.333  # =47F

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterHeatPump_Monthly, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["COP_1"] = self.COP_1
        d["ambient_temp_1"] = self.ambient_temp_1
        d["COP_2"] = self.COP_2
        d["ambient_temp_2"] = self.ambient_temp_2
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterHeatPump_Monthly
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.COP_1 = _input_dict["COP_1"]
        new_obj.ambient_temp_1 = _input_dict["ambient_temp_1"]
        new_obj.COP_2 = _input_dict["COP_2"]
        new_obj.ambient_temp_2 = _input_dict["ambient_temp_2"]
        return new_obj


class PhHvacHotWaterHeaterHeatPump_Annual(PhHvacHotWaterHeater):
    """A heat pump hot water heater using a single annual COP value.

    Attributes:
        annual_COP (Optional[float]): Annual coefficient of performance.
        total_system_perf_ratio (Optional[float]): Total system performance ratio.
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterHeatPump_Annual, self).__init__()
        self.annual_COP = None  # type: (float | None)
        self.total_system_perf_ratio = None  # type: (float | None)

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterHeatPump_Annual, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["annual_COP"] = self.annual_COP
        d["total_system_perf_ratio"] = self.total_system_perf_ratio
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterHeatPump_Annual
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.annual_COP = _input_dict["annual_COP"]
        new_obj.total_system_perf_ratio = _input_dict["total_system_perf_ratio"]
        return new_obj


class PhHvacHotWaterHeaterHeatPump_Inside(PhHvacHotWaterHeater):
    """A heat pump hot water heater located inside conditioned space, rated by annual energy factor.

    Attributes:
        annual_COP (Optional[float]): Annual coefficient of performance.
        total_system_perf_ratio (Optional[float]): Total system performance ratio.
        annual_energy_factor (Optional[float]): Annual energy factor (UEF or EF).
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterHeatPump_Inside, self).__init__()
        self.annual_COP = None  # type: (float | None)
        self.total_system_perf_ratio = None  # type: (float | None)
        self.annual_energy_factor = None  # type: (float | None)

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterHeatPump_Inside, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["annual_COP"] = self.annual_COP
        d["total_system_perf_ratio"] = self.total_system_perf_ratio
        d["annual_energy_factor"] = self.annual_energy_factor
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterHeatPump_Inside
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.annual_COP = _input_dict["annual_COP"]
        if _input_dict.get("heater_type") == "PhHvacHotWaterHeaterHeatPump":
            # -- Written before v1.28.10, when the ratio was 'annual_system_perf_ratio'
            new_obj.total_system_perf_ratio = _input_dict["annual_system_perf_ratio"]
        else:
            new_obj.total_system_perf_ratio = _input_dict["total_system_perf_ratio"]
        new_obj.annual_energy_factor = _input_dict["annual_energy_factor"]
        return new_obj


class PhHvacHotWaterHeaterUserDefined(PhHvacHotWaterHeater):
    """A hot water heater given by its performance ratio and its fuel's factors.

    For a heater that no other type describes, such as a tankless heater or a tank rated by EF or
    UEF. The values are the ones the target program asks for: a rating is converted to a
    performance ratio before it is set here. None means "not given".

    Attributes:
        performance_ratio (Optional[float]): Energy input / heat output. 1 / efficiency or 1 / EF.
        source_energy_factor (Optional[float]): Source Energy Factor of the fuel (kWh/kWh).
        co2e_factor (Optional[float]): CO2e Factor of the fuel (g/kWh).
    """

    def __init__(self):
        super(PhHvacHotWaterHeaterUserDefined, self).__init__()
        self.performance_ratio = None  # type: (float | None)
        self.source_energy_factor = None  # type: (float | None)
        self.co2e_factor = None  # type: (float | None)

    def to_dict(self, _include_properties=False):
        # type: (bool) -> Dict[str, Any]
        d = super(PhHvacHotWaterHeaterUserDefined, self).to_dict()
        d["heater_type"] = self.__class__.__name__
        d["percent_coverage"] = self.percent_coverage
        d["in_conditioned_space"] = self.in_conditioned_space
        d["performance_ratio"] = self.performance_ratio
        d["source_energy_factor"] = self.source_energy_factor
        d["co2e_factor"] = self.co2e_factor
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> PhHvacHotWaterHeaterUserDefined
        new_obj = cls()
        new_obj.identifier = _input_dict["identifier"]
        new_obj.display_name = _input_dict["display_name"]
        new_obj.user_data = _input_dict.get("user_data", {})
        new_obj.percent_coverage = _input_dict["percent_coverage"]
        new_obj.in_conditioned_space = _input_dict["in_conditioned_space"]
        new_obj.performance_ratio = _input_dict["performance_ratio"]
        new_obj.source_energy_factor = _input_dict["source_energy_factor"]
        new_obj.co2e_factor = _input_dict["co2e_factor"]
        return new_obj


# -- Heater Builder -----------------------------------------------------------


class PhHvacHotWaterHeaterBuilder(object):
    """Factory class for constructing PhHvacHotWaterHeater objects from dictionaries.

    Attributes:
        heaters (Dict[str, type]): Mapping of heater type name strings to their classes.
    """

    heaters = {
        "PhHvacHotWaterHeaterElectric": PhHvacHotWaterHeaterElectric,
        "PhHvacHotWaterHeaterBoiler": PhHvacHotWaterHeaterBoiler,
        "PhHvacHotWaterHeaterBoilerWood": PhHvacHotWaterHeaterBoilerWood,
        "PhHvacHotWaterHeaterDistrict": PhHvacHotWaterHeaterDistrict,
        "PhHvacHotWaterHeaterHeatPump_Annual": PhHvacHotWaterHeaterHeatPump_Annual,
        "PhHvacHotWaterHeaterHeatPump_Monthly": PhHvacHotWaterHeaterHeatPump_Monthly,
        "PhHvacHotWaterHeaterHeatPump_Inside": PhHvacHotWaterHeaterHeatPump_Inside,
        "PhHvacHotWaterHeaterUserDefined": PhHvacHotWaterHeaterUserDefined,
    }

    # -- Heater types renamed in v1.28.10: the old single heat-pump class became '_Inside'
    # -- (same attributes, and PHX mapped both to the same PHX device).
    legacy_heater_types = {
        "PhHvacHotWaterHeaterHeatPump": "PhHvacHotWaterHeaterHeatPump_Inside",
    }

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (dict) -> PhHvacHotWaterHeater

        heater_type = _input_dict.get("heater_type")
        if heater_type is None:
            raise UnknownPhHvacHotWaterHeaterTypeError(cls.heaters.keys(), heater_type)
        heater_type = cls.legacy_heater_types.get(heater_type, heater_type)

        heater_class = cls.heaters[heater_type]
        new_heater = heater_class.from_dict(_input_dict)

        return new_heater

    def __str__(self):
        return "{}()".format(self.__class__.__name__)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)
