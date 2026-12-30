# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Utility functions for reading a year of values from any type of Honeybee-Energy schedule."""

from __future__ import division

try:
    from honeybee_energy.schedule.fixedinterval import ScheduleFixedInterval
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_energy:\n\t{}".format(e))


def _greatest_common_divisor(_a, _b):
    # type: (int, int) -> int
    """Python 2.7 has no math.gcd, and Python 3.9+ has no fractions.gcd."""
    while _b:
        _a, _b = _b, _a % _b
    return _a


def schedule_timestep(_schedule):
    # type: (ScheduleRuleset | ScheduleFixedInterval) -> int
    """Return the number of values per hour that a schedule needs to show each of its changes.

    Arguments:
    ----------
        * _schedule (ScheduleRuleset | ScheduleFixedInterval): The schedule to get the timestep for.

    Returns:
    --------
        * (int): The number of values per hour. A divisor of 60.
    """
    if isinstance(_schedule, ScheduleFixedInterval):
        return 60 if _schedule.interpolate else _schedule.timestep  # -- As for an interpolated ruleset

    minutes = 60
    for day in _schedule.typical_day_schedules:
        if day.interpolate:
            return 60  # -- The value changes all the time
        for time in day.times:
            minutes = _greatest_common_divisor(minutes, time.minute)
    return 60 // minutes


def common_timestep(_schedules):
    # type: (Iterable[ScheduleRuleset | ScheduleFixedInterval]) -> int
    """Return the lowest number of values per hour that shows each change of all the schedules.

    Arguments:
    ----------
        * _schedules (Iterable[ScheduleRuleset | ScheduleFixedInterval]): The schedules to read together.

    Returns:
    --------
        * (int): The number of values per hour. A divisor of 60, and 1 if there are no schedules.
    """
    timestep = 1
    for schedule in _schedules:
        other = schedule_timestep(schedule)
        timestep = timestep * other // _greatest_common_divisor(timestep, other)
    return timestep


def _fixed_interval_year(_schedule, _timestep):
    # type: (ScheduleFixedInterval, int) -> list[float]
    """Return a calendar year of values at a timestep that is a multiple of the schedule's own.

    The 'placeholder_value' applies where the schedule has no value. This does not use Honeybee's
    'values_at_timestep', which returns too few values for a leap year that starts after 1 January.
    """
    # -- Interpolate only between the schedule's own values, never with the placeholder. The arithmetic is
    # -- in the same order as in Honeybee, so that a ScheduleRuleset gives exactly the same values.
    steps = _timestep // _schedule.timestep
    values = list(_schedule.values)
    if _schedule.interpolate:
        next_values = values[1:] + values[:1]
        values = [a + (i / steps) * (b - a) for a, b in zip(values, next_values) for i in range(steps)]
    else:
        values = [value for value in values for _ in range(steps)]

    values_per_day = 24 * _timestep
    year = [_schedule.placeholder_value] * ((366 if _schedule.is_leap_year else 365) * values_per_day)
    start = (_schedule.start_date.doy - 1) * values_per_day
    for i, value in enumerate(values):
        year[(start + i) % len(year)] = value
    return year


def annual_schedule_values(_schedule, _timestep=None):
    # type: (ScheduleRuleset | ScheduleFixedInterval, int | None) -> list[float]
    """Return the values of a schedule for a 365-day year, starting on 1 January.

    29 February is left out of a leap year, so that the values of two schedules always line up.

    Arguments:
    ----------
        * _schedule (ScheduleRuleset | ScheduleFixedInterval): The schedule to read.
        * _timestep (int | None): The number of values per hour. Must be a multiple of the schedule's
            timestep (see 'schedule_timestep' and 'common_timestep') and a divisor of 60.
            default=None, for the schedule's timestep.

    Returns:
    --------
        * (list[float]): The values. The length is 8760 x the timestep.
    """
    own_timestep = schedule_timestep(_schedule)
    timestep = own_timestep if _timestep is None else _timestep
    if timestep not in ScheduleFixedInterval.VALIDTIMESTEPS or timestep % own_timestep != 0:
        raise ValueError(
            "Error: Cannot read the schedule '{}' at {} values per hour. Use a multiple of {} that divides 60.".format(
                _schedule.display_name, timestep, own_timestep
            )
        )

    if not isinstance(_schedule, ScheduleFixedInterval):
        # -- Honeybee reads an interpolated ScheduleDay one value early. Line up each of those days with a
        # -- ScheduleFixedInterval, and keep the day's own first value. Honeybee's year starts on a Sunday (1).
        values = list(_schedule.values(timestep=timestep))
        per_day = 24 * timestep
        for i in range(365):
            rules = (rule for rule in _schedule.schedule_rules if rule.does_rule_apply(i + 1, i % 7 + 1))
            rule = next(rules, None)
            day = _schedule.default_day_schedule if rule is None else rule.schedule_day
            if day.interpolate:
                start, end = i * per_day, (i + 1) * per_day
                values[start + 1 : end] = values[start : end - 1]
        return values

    year = _fixed_interval_year(_schedule, timestep)
    if _schedule.is_leap_year:
        del year[59 * 24 * timestep : 60 * 24 * timestep]  # -- 29 February
    return year
