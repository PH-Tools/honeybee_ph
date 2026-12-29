"""Tests for honeybee_ph_utils.schedules."""

from honeybee_ph_utils.schedules import _schedule_values


class _FixedIntervalSchedule:
    # -- ScheduleFixedInterval.values is a plain tuple for its own period,
    # -- while values_at_timestep() expands it to the whole year.
    values = (0.0, 0.5, 1.0)

    def values_at_timestep(self, timestep):
        assert timestep == 1
        return (0.0, 0.5, 1.0, 0.5)


class _RulesetSchedule:
    # -- ScheduleRuleset.values() is a method.
    def values(self):
        return (1.0, 0.5, 0.0)


def test_schedule_values_reads_a_fixed_interval_schedule():
    assert _schedule_values(_FixedIntervalSchedule()) == (0.0, 0.5, 1.0, 0.5)


def test_schedule_values_reads_a_ruleset_schedule():
    assert _schedule_values(_RulesetSchedule()) == (1.0, 0.5, 0.0)
