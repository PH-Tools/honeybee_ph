"""Tests for honeybee_ph_utils.schedules, .schedule_values and .occupancy, with real Honeybee schedules."""

import pytest
from honeybee.room import Room
from honeybee_energy.load.people import People
from honeybee_energy.load.ventilation import Ventilation
from honeybee_energy.schedule.day import ScheduleDay
from honeybee_energy.schedule.fixedinterval import ScheduleFixedInterval
from honeybee_energy.schedule.rule import ScheduleRule
from honeybee_energy.schedule.ruleset import ScheduleRuleset
from ladybug.dt import Date, Time

from honeybee_ph_utils.occupancy import hb_room_annual_avg_occupancy
from honeybee_ph_utils.schedule_values import annual_schedule_values
from honeybee_ph_utils.schedules import calc_four_part_vent_sched_values_from_hb_room

DAY = [0.2] * 8 + [1.0] * 10 + [0.5] * 6


def _room(_people_schedule=None, _vent_schedule=None):
    """Return a Room with 10 people x 0.01 = 0.1 m3/s for the people, and 0.2 m3/s for the zone."""
    room = Room.from_box("Room", 10, 10, 3)
    energy = room.properties.energy
    if _people_schedule is not None:
        energy.people = People("People", 0.1, _people_schedule)
    energy.ventilation = Ventilation("Ventilation", flow_per_person=0.01, flow_per_zone=0.2, schedule=_vent_schedule)
    return room


def _periods(_room, **kwargs):
    """Return the hours per day and the speed of each period, from high to minimum."""
    sched = calc_four_part_vent_sched_values_from_hb_room(_room, **kwargs)
    return [
        value
        for period in (sched.high, sched.standard, sched.basic, sched.minimum)
        for value in (period.period_operating_hours, period.period_speed)
    ]


def _half_hour_ruleset():
    """Return a schedule that is on from 08:30 to 16:00."""
    day = ScheduleDay("Half_Hour_Day", [0, 1, 0], [Time(0, 0), Time(8, 30), Time(16, 0)])
    return ScheduleRuleset("Half_Hour", day)


@pytest.mark.parametrize("fixed_loads", [("people",), ("ventilation",), ("people", "ventilation")], ids="+".join)
@pytest.mark.parametrize("use_dcv", [True, False])
def test_a_fixed_interval_schedule_gives_the_same_result_as_the_same_ruleset(fixed_loads, use_dcv):
    ruleset = ScheduleRuleset.from_daily_values("Ruleset", DAY)
    fixed = ScheduleFixedInterval("Fixed", DAY * 365)
    room = _room(
        fixed if "people" in fixed_loads else ruleset,
        fixed if "ventilation" in fixed_loads else ruleset,
    )

    result = _periods(room, _use_dcv=use_dcv)

    assert result == pytest.approx(_periods(_room(ruleset, ruleset), _use_dcv=use_dcv))
    assert result == pytest.approx([10, 1, 0, 0, 6, 0.5, 8, 0.2] if use_dcv else [24, 1, 0, 0, 0, 0, 0, 0])


def test_a_half_hourly_schedule_gives_the_same_result_as_the_same_ruleset():
    """08:30 to 16:00 is 7.5 hours, not the 7 that one value per hour finds."""
    fixed = ScheduleFixedInterval("Fixed", ([0] * 17 + [1] * 15 + [0] * 16) * 365, timestep=2)

    result = _periods(_room(fixed, fixed))

    assert result == pytest.approx([7.5, 1, 0, 0, 0, 0, 16.5, 0])
    assert result == pytest.approx(_periods(_room(_half_hour_ruleset(), _half_hour_ruleset())))


@pytest.mark.parametrize(
    ("schedule", "hours_on"),
    [
        (ScheduleFixedInterval("Quarter_Hourly", [0, 1, 1, 1] * 8760, timestep=4), 18.0),
        (ScheduleFixedInterval("Leap_Year", [0, 1] * 4392, start_date=Date(1, 1, leap_year=True)), 12.0),
        (ScheduleFixedInterval("Leap_July", [0, 1] * 4392, start_date=Date(7, 1, leap_year=True)), 12.0),
        # -- 73 of the 365 days. The placeholder value applies to the other days.
        (ScheduleFixedInterval("Part_Year", [1] * 73 * 24, start_date=Date(3, 1)), 4.8),
        (ScheduleFixedInterval("Part_Year_On", [0] * 73 * 24, placeholder_value=1), 19.2),
    ],
    ids=["quarter-hourly", "leap year", "leap year from July", "part of the year on", "part of the year off"],
)
def test_every_value_of_a_fixed_interval_schedule_counts(schedule, hours_on):
    room = _room(schedule, schedule)

    assert _periods(room) == pytest.approx([hours_on, 1, 0, 0, 0, 0, 24 - hours_on, 0])
    assert hb_room_annual_avg_occupancy(room) == pytest.approx(10 * hours_on / 24)


@pytest.mark.parametrize(
    ("vent_schedule", "expected"),
    [
        # -- The zone airflow is on every second hour, or in the last third of each hour.
        (ScheduleFixedInterval("Hourly", [0, 1] * 4380), [6, 1, 6, 2 / 3, 6, 1 / 3, 6, 0]),
        (ScheduleFixedInterval("Third", [0, 0, 1] * 8760, timestep=3), [8, 1, 0, 0, 4, 1 / 3, 12, 0]),
    ],
    ids=["1 and 2 per hour", "3 and 2 per hour"],
)
def test_schedules_of_different_timesteps_line_up(vent_schedule, expected):
    """The people are present in the second half of each hour."""
    people = ScheduleFixedInterval("Half_Hourly", [0, 1] * 8760, timestep=2)

    assert _periods(_room(people, vent_schedule)) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("people_schedule", "days_on"),
    [
        # -- The first of the 74 days is 29 February, which is left out.
        (ScheduleFixedInterval("Leap", [1] * 74 * 24, start_date=Date(2, 29, leap_year=True)), range(59, 132)),
        (ScheduleFixedInterval("New_Year", [1] * 73 * 24, start_date=Date(12, 17)), [*range(350, 365), *range(58)]),
    ],
    ids=["from 29 February", "over the new year"],
)
def test_the_values_start_on_the_start_date(people_schedule, days_on):
    """The people are present on the same days as the zone airflow is on, so there is no partial airflow."""
    year = [float(day in days_on) for day in range(365) for _ in range(24)]

    result = _periods(_room(people_schedule, ScheduleFixedInterval("Year", year)))

    assert result == pytest.approx([4.8, 1, 0, 0, 0, 0, 19.2, 0])


def _interpolated_pair(_day):
    """Return a ruleset and a fixed-interval schedule which interpolate between the same 24 values each day."""
    # -- A ScheduleDay reaches each value at the end of its hour, and a ScheduleFixedInterval at the start.
    times = [Time(hour, 0) for hour in range(24)]
    ruleset = ScheduleRuleset("Ruleset", ScheduleDay("Day", _day[1:] + _day[:1], times, interpolate=True))
    return ruleset, ScheduleFixedInterval("Fixed", _day * 365, interpolate=True)


def test_an_interpolated_fixed_interval_schedule_gives_the_same_result_as_the_same_ruleset():
    ruleset, fixed = _interpolated_pair([0.0] * 6 + [0.1, 0.35, 0.8, 1.0, 1.0, 0.9, 0.7, 0.3] + [0.0] * 10)
    expected = pytest.approx(_periods(_room(ruleset, ruleset)))

    assert _periods(_room(fixed, fixed)) == expected
    assert _periods(_room(fixed, ruleset)) == expected
    assert _periods(_room(ruleset, fixed)) == expected


def test_interpolated_schedules_that_add_up_to_a_constant_airflow():
    """The zone airflow goes down as the people arrive, so the total is always half of the peak."""
    day = [0.0] * 6 + [0.25, 0.5, 0.75] + [1.0] * 6 + [0.75, 0.5, 0.25] + [0.0] * 6
    for people in _interpolated_pair(day):
        for vent in _interpolated_pair([1 - value for value in day]):
            room = _room(people, vent)
            room.properties.energy.ventilation = Ventilation(
                "Equal", flow_per_person=0.01, flow_per_zone=0.1, schedule=vent
            )
            assert _periods(room) == pytest.approx([24, 0.5, 0, 0, 0, 0, 0, 0])


def test_each_interpolated_day_starts_with_its_own_value():
    """People on weekdays only, and the zone airflow on weekends only, so the total is always half of the peak."""
    on, off = (ScheduleDay(name, [value], interpolate=True) for name, value in (("On", 1), ("Off", 0)))
    weekday = ScheduleRule(on)
    weekday.apply_weekday = True
    ruleset = ScheduleRuleset("Weekdays", off, [weekday])
    # -- Honeybee starts the year on a Sunday.
    weekend = [float(day % 7 in (0, 6)) for day in range(365) for _ in range(24)]
    room = _room(ruleset)
    room.properties.energy.ventilation = Ventilation(
        "Equal", flow_per_person=0.01, flow_per_zone=0.1, schedule=ScheduleFixedInterval("Weekend", weekend)
    )

    assert _periods(room) == pytest.approx([24, 0.5, 0, 0, 0, 0, 0, 0])


def test_an_interpolated_value_on_the_limit_of_two_periods():
    """Float noise must not put the same value into a different period for each type of schedule."""
    ruleset, fixed = _interpolated_pair([0.0, 0.0, 0.1] * 8)

    assert annual_schedule_values(ruleset) == annual_schedule_values(fixed)
    assert _periods(_room(None, ruleset)) == _periods(_room(None, fixed))


def test_an_interpolated_schedule_is_not_interpolated_with_the_placeholder():
    """Half a day at 1 and half a day at 0.5, on 1 March."""
    schedule = ScheduleFixedInterval(
        "One_Day", [1] * 12 + [0.5] * 12, start_date=Date(3, 1), placeholder_value=0, interpolate=True
    )

    values = annual_schedule_values(schedule)

    assert len(values) == 8760 * 60
    start = 59 * 24 * 60
    assert values[start - 60 : start] == [0] * 60
    assert values[start : start + 60] == [1] * 60
    assert values[start + 24 * 60 : start + 25 * 60] == [0] * 60
    # -- Honeybee has the same values. (It adds 59 values too many at the end of the year.)
    pairs = zip(values, schedule.values_at_timestep(60))
    assert max(abs(a - b) for a, b in pairs) < 1e-9


def test_an_interpolated_ruleset_is_read_at_each_minute():
    """The value rises from 0 at 08:00 to 1 at the end of the day: a mean of 8 hours."""
    ramp = ScheduleDay("Ramp", [0, 1], [Time(0, 0), Time(8, 0)], interpolate=True)

    values = annual_schedule_values(ScheduleRuleset("Ramp", ramp))

    assert len(values) == 8760 * 60
    assert sum(values) / len(values) * 24 == pytest.approx(8, abs=0.01)


def _ruleset_with_a_stepped_day(*_days):
    """Return a schedule with a ramp each day, and a stepped day (on until 12:30) on the given days of the week."""
    ramp = ScheduleDay("Ramp", [0, 1], [Time(0, 0), Time(8, 0)], interpolate=True)
    stepped = ScheduleDay("Stepped", [1, 0], [Time(0, 0), Time(12, 30)])
    return ScheduleRuleset("Mixed", ramp, [ScheduleRule.from_days_applied(stepped, _days)])


def test_an_unused_stepped_rule_does_not_change_the_values():
    ruleset = _ruleset_with_a_stepped_day()

    assert annual_schedule_values(ruleset) == annual_schedule_values(
        ScheduleRuleset("Ramp", ruleset.default_day_schedule.duplicate())
    )


def test_only_the_interpolated_days_of_a_ruleset_are_moved():
    ruleset = _ruleset_with_a_stepped_day("saturday")
    ramp = ruleset.default_day_schedule.values_at_timestep(60)

    values = annual_schedule_values(ruleset)

    # -- Honeybee starts the year on a Sunday, so each seventh day is a Saturday.
    for day in range(365):
        expected = [1] * 750 + [0] * 690 if day % 7 == 6 else ramp[:1] + ramp[:-1]
        assert values[day * 1440 : (day + 1) * 1440] == expected


def test_an_interpolated_day_from_a_rule_is_moved_on_the_dates_of_the_rule():
    """A stepped day (on until 12:30), but a ramp on each day of March."""
    ramp = ScheduleDay("Ramp", [0, 1], [Time(0, 0), Time(8, 0)], interpolate=True)
    march = ScheduleRule.from_days_applied(ramp, ["all"], Date(3, 1), Date(3, 31))
    stepped = ScheduleDay("Stepped", [1, 0], [Time(0, 0), Time(12, 30)])
    ramp_values = ramp.values_at_timestep(60)

    values = annual_schedule_values(ScheduleRuleset("Mixed", stepped, [march]))

    for day in range(365):
        expected = ramp_values[:1] + ramp_values[:-1] if 59 <= day < 90 else [1] * 750 + [0] * 690
        assert values[day * 1440 : (day + 1) * 1440] == expected


@pytest.mark.parametrize("timestep", [-2, 0, 1, 14])
@pytest.mark.parametrize(
    "schedule", [_half_hour_ruleset(), ScheduleFixedInterval("Fixed", [0, 1] * 8760, timestep=2)], ids=["rule", "fixed"]
)
def test_a_timestep_that_does_not_fit_is_refused(schedule, timestep):
    """1 would drop values, and Honeybee has no schedule with 14 values per hour."""
    with pytest.raises(ValueError, match="multiple of 2 that divides 60"):
        annual_schedule_values(schedule, timestep)


def test_a_missing_schedule_is_a_constant_schedule():
    """People without a ventilation schedule: the zone airflow (2/3 of the peak) is always on."""
    people = ScheduleFixedInterval("Half_Hourly", [0, 1] * 8760, timestep=2)

    assert _periods(_room(people, None)) == pytest.approx([12, 1, 0, 0, 0, 0, 12, 2 / 3])
    assert _periods(_room(None, None)) == pytest.approx([24, 1, 0, 0, 0, 0, 0, 0])


def test_a_room_without_ventilation():
    room = Room.from_box("Room", 10, 10, 3)

    assert _periods(room) == [1, 1, 0, 0, 0, 0, 0, 0]


def test_annual_average_occupancy_of_a_ruleset():
    assert hb_room_annual_avg_occupancy(_room(_half_hour_ruleset())) == pytest.approx(10 * 7.5 / 24)


def test_annual_average_occupancy_of_a_room_without_people():
    assert hb_room_annual_avg_occupancy(_room()) == 0
