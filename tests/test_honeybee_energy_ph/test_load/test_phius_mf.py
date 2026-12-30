import itertools

import pytest
from honeybee.room import Room
from honeybee_energy.load.equipment import ElectricEquipment
from honeybee_energy.load.lighting import Lighting
from honeybee_energy.programtype import ProgramType
from honeybee_energy.schedule.fixedinterval import ScheduleFixedInterval
from honeybee_energy.schedule.ruleset import ScheduleRuleset

from honeybee_energy_ph.load.phius_mf import (
    PhiusNonResProgram,
    PhiusNonResProgramCollection,
    PhiusNonResRoom,
    PhiusResidentialStory,
)
from honeybee_ph import space


def test_phius_residential_story():
    phius_story = PhiusResidentialStory([], "M2")
    assert phius_story.story_number == "001"


# -----------------------------------------------------------------------------
# -- Test the class


def test_sort_phius_residential_stories():
    a = PhiusResidentialStory([], "M2")
    a.story_number = "001"

    b = PhiusResidentialStory([], "M2")
    b.story_number = "002"

    c = PhiusResidentialStory([], "M2")
    c.story_number = "003"

    d = PhiusResidentialStory([], "M2")
    d.story_number = "004"

    stories_sorted = sorted([d, b, c, a])
    assert stories_sorted == [a, b, c, d]


def test_phius_mf_non_res():
    a = PhiusNonResRoom()
    assert a is not None


def test_program_name_with_commas_stays_in_one_workbook_column():
    program = PhiusNonResProgram()
    program.name = "Office, North, 2"

    assert program.to_phius_mf_workbook().split(",") == ["Office; North; 2", "365", "0.0", "0.0", "0.0"]
    assert program.name == "Office, North, 2"


def test_space_and_program_names_keep_the_room_row_aligned():
    room = PhiusNonResRoom()
    room.program_type.name = "Office, North"
    room.name = "Desk, 1"

    row = room.to_phius_mf_workbook().split(",")

    assert row == ["Office; North", "", "", "Desk; 1", "N", "1", "0.0", "0.0"]
    assert row[0] == room.program_type.to_phius_mf_workbook().split(",")[0]
    assert room.name == "Desk, 1"


def test_phius_mf_non_res_from_space(floor_segment_geometry):
    sp = space.Space()

    # Build the Floor Segments
    flr_seg_1 = space.SpaceFloorSegment()
    flr_seg_1.geometry = floor_segment_geometry.flr_segment_1

    # Build the Floors
    floor_1 = space.SpaceFloor()
    floor_1.add_floor_segment(flr_seg_1)
    floor_1.geometry = floor_segment_geometry.flr_segment_1

    # Build the Volumes
    vol_1 = space.SpaceVolume()
    vol_1.floor = floor_1
    vol_1.avg_ceiling_height = 2.5

    sp.add_new_volumes([vol_1])

    a = PhiusNonResRoom.from_ph_space(sp, "M2")
    assert a.reference_floor_area_ft2 == 1076.3899999999999
    assert a.reference_floor_area_m2 == 100


def _make_hb_room(identifier, lighting=None, electric_equipment=None):
    room = Room.from_box(identifier, 5.0, 5.0, 3.0)
    program = ProgramType(identifier + "_prog", lighting=lighting, electric_equipment=electric_equipment)
    room.properties.energy.program_type = program
    return room


def _lighting(watts_per_area=10.0):
    """10 W/m2 at 50% all year: 12 full-load hours each day."""
    return Lighting("test_lighting", watts_per_area, ScheduleRuleset.from_constant_value("half_on_lighting", 0.5))


def _electric_equipment():
    """4 W/m2 at 25% all year: 4 W/m2 * 2,190 full-load hours = 8.76 kWh/m2."""
    return ElectricEquipment("test_equip", 4.0, ScheduleRuleset.from_constant_value("quarter_on_equip", 0.25))


def test_phius_non_res_program_with_both_loads():
    room = _make_hb_room("both_loads", lighting=_lighting(), electric_equipment=_electric_equipment())
    prog = PhiusNonResProgram.from_hb_room(room)
    assert prog.operating_hours_day == 12.0
    assert prog.lighting_W_per_m2 == 10.0
    assert prog.mel_kWh_m2_yr == 8.76
    assert prog.mel_w_m2 == 4.0


def test_phius_non_res_program_missing_lighting():
    room = _make_hb_room("no_lighting", lighting=None, electric_equipment=_electric_equipment())
    prog = PhiusNonResProgram.from_hb_room(room)
    assert prog.operating_hours_day == 0.0
    assert prog.lighting_W_per_m2 == 0.0
    assert prog.mel_kWh_m2_yr == 8.76
    assert prog.mel_w_m2 == 4.0


def test_phius_non_res_program_missing_electric_equipment():
    room = _make_hb_room("no_elec", lighting=_lighting(), electric_equipment=None)
    prog = PhiusNonResProgram.from_hb_room(room)
    assert prog.operating_hours_day == 12.0
    assert prog.lighting_W_per_m2 == 10.0
    assert prog.mel_kWh_m2_yr == 0.0
    assert prog.mel_w_m2 == 0.0


def test_phius_non_res_program_missing_both_loads():
    room = _make_hb_room("no_loads", lighting=None, electric_equipment=None)
    prog = PhiusNonResProgram.from_hb_room(room)
    assert prog.operating_hours_day == 0.0
    assert prog.lighting_W_per_m2 == 0.0
    assert prog.mel_kWh_m2_yr == 0.0
    assert prog.mel_w_m2 == 0.0


@pytest.mark.parametrize(
    "load_name, load_class, message",
    [
        ("lighting", Lighting, "Room Lighting Schedule must be a ScheduleRuleset"),
        ("electric_equipment", ElectricEquipment, "Electric Equipment Schedule must be a ScheduleRuleset"),
    ],
)
def test_phius_non_res_program_refuses_a_schedule_that_is_not_a_ruleset(load_name, load_class, message):
    """The other load is missing, which must not skip the check."""
    load = load_class("test_load", 10.0, ScheduleFixedInterval("fixed_schedule", [0.5] * 8760))
    room = _make_hb_room("fixed_interval", **{load_name: load})
    with pytest.raises(ValueError, match=message):
        PhiusNonResProgram.from_hb_room(room)


# -----------------------------------------------------------------------------
# -- HB Rooms which share a program, but not its loads
# -- https://github.com/PH-Tools/honeybee_ph/issues/284


def _nonres_room(hb_room):
    nonres_room = PhiusNonResRoom()
    nonres_room.name = hb_room.identifier
    nonres_room.program_type = PhiusNonResProgram.from_hb_room(hb_room)
    return nonres_room


def _office_rooms(*names):
    program = ProgramType("Office", lighting=_lighting(), electric_equipment=_electric_equipment())
    rooms = [Room.from_box(name, 5.0, 5.0, 3.0) for name in names]
    for room in rooms:
        room.properties.energy.program_type = program
    return rooms


def _workbook_rows(hb_rooms):
    """Return the program rows, and the program name of each room row by the name of the room."""
    nonres_rooms = [_nonres_room(rm) for rm in hb_rooms]
    collection = PhiusNonResProgramCollection()
    for nonres_room in nonres_rooms:
        collection.add_program(nonres_room.program_type)
    program_rows = [row.split(",") for row in collection.to_phius_mf_workbook()]
    room_rows = [nonres_room.to_phius_mf_workbook().split(",") for nonres_room in nonres_rooms]
    return program_rows, {row[3]: row[0] for row in room_rows}


def _lighting_by_room(program_rows, program_names):
    """Return the lighting power (W/m2) which the calculator finds for each room, with the name of its program."""
    lighting = {row[0]: float(row[3]) / 0.09290304 for row in program_rows}
    assert len(lighting) == len(program_rows)  # -- No two rows with the same name
    return {room: pytest.approx(lighting[name]) for room, name in program_names.items()}


@pytest.mark.parametrize("order", [(0, 1, 2), (2, 1, 0), (1, 2, 0)])
def test_rooms_with_the_same_program_and_different_loads_get_their_own_program_row(order):
    rooms = _office_rooms("A", "B", "C")
    for room, watts in zip(rooms[1:], (20.0, 30.0)):
        room.properties.energy.lighting = _lighting(watts)

    program_rows, program_names = _workbook_rows([rooms[i] for i in order])

    assert sorted(row[0] for row in program_rows) == ["Office", "Office (2)", "Office (3)"]
    assert _lighting_by_room(program_rows, program_names) == {"A": 10.0, "B": 20.0, "C": 30.0}


@pytest.mark.parametrize("reverse", [False, True])
def test_a_load_missing_on_one_room_and_overridden_on_the_other_gives_two_program_rows(reverse):
    rooms = _office_rooms("A", "B")
    for room in rooms:
        room.properties.energy.program_type = ProgramType("Office", electric_equipment=_electric_equipment())
    rooms[1].properties.energy.lighting = _lighting()

    program_rows, program_names = _workbook_rows(rooms[::-1] if reverse else rooms)

    assert _lighting_by_room(program_rows, program_names) == {"A": 0.0, "B": 10.0}


@pytest.mark.parametrize(
    "load_name, load, column, expected",
    [
        ("lighting", Lighting("l", 10.0, ScheduleRuleset.from_constant_value("on", 1.0)), 2, (12.0, 24.0)),
        (
            "electric_equipment",
            ElectricEquipment("e", 8.0, ScheduleRuleset.from_constant_value("quarter", 0.25)),
            4,
            (8.76 * 0.09290304, 17.52 * 0.09290304),
        ),
    ],
    ids=["operating_hours", "annual_mel"],
)
def test_each_value_of_the_program_row_is_compared(load_name, load, column, expected):
    rooms = _office_rooms("A", "B")
    setattr(rooms[1].properties.energy, load_name, load)

    program_rows, program_names = _workbook_rows(rooms)

    values = {row[0]: float(row[column]) for row in program_rows}
    assert (values[program_names["A"]], values[program_names["B"]]) == pytest.approx(expected)


def test_rooms_with_the_same_annual_mel_share_a_program_row_and_keep_their_own_mel_power():
    """The MEL power is in the room row, not in the program row."""
    rooms = _office_rooms("A", "B")
    rooms[1].properties.energy.electric_equipment = ElectricEquipment(
        "e", 2.0, ScheduleRuleset.from_constant_value("half", 0.5)
    )
    nonres_rooms = [_nonres_room(room) for room in rooms]
    collection = PhiusNonResProgramCollection()
    for nonres_room in nonres_rooms:
        collection.add_program(nonres_room.program_type)

    assert len(collection.programs) == 1
    room_rows = [nonres_room.to_phius_mf_workbook().split(",") for nonres_room in nonres_rooms]
    assert [(row[0], float(row[-1])) for row in room_rows] == [("Office", 4.0), ("Office", 2.0)]


def test_rooms_with_the_same_program_and_the_same_loads_give_one_program_row():
    """Room B has its own Lighting, with a rounding difference, like a load set in watts for the room."""
    rooms = _office_rooms("A", "B")
    rooms[1].properties.energy.lighting = _lighting(10.0 + 1e-12)

    program_rows, program_names = _workbook_rows(rooms)

    assert [row[0] for row in program_rows] == ["Office"]
    assert program_names == {"A": "Office", "B": "Office"}


def _program(name, lighting_W_per_m2):
    program = PhiusNonResProgram()
    program.name = name
    program.lighting_W_per_m2 = lighting_W_per_m2
    return program


@pytest.mark.parametrize("reverse", [False, True])
def test_a_literal_semicolon_keeps_its_program_name_when_a_comma_is_replaced(reverse):
    rooms = [PhiusNonResRoom(), PhiusNonResRoom()]
    rooms[0].program_type = _program("Office, North", 10.0)
    rooms[1].program_type = _program("Office; North", 20.0)
    collection = PhiusNonResProgramCollection()
    for room in reversed(rooms) if reverse else rooms:
        collection.add_program(room.program_type)

    rows = [row.split(",") for row in collection.to_phius_mf_workbook()]
    names = {i: room.to_phius_mf_workbook().split(",")[0] for i, room in enumerate(rooms)}

    assert names[1] == "Office; North"
    assert _lighting_by_room(rows, names) == {0: 10.0, 1: 20.0}


def test_a_program_keeps_its_own_name_when_the_same_name_is_generated_for_another():
    """Two rooms have the loads which get a generated name, and two have a program with that name."""
    loads = [("Office", 10.0), ("Office", 20.0), ("Office", 20.0), ("Office (2)", 5.0), ("Office (2)", 5.0)]
    for order in itertools.permutations(range(5)):
        programs = [_program(*args) for args in loads]
        collection = PhiusNonResProgramCollection()
        for i in order:
            collection.add_program(programs[i])

        assert [program.name for program in programs[3:]] == ["Office (2)"] * 2
        assert sorted(program.name for program in collection.programs) == ["Office", "Office (2)", "Office (3)"]
        for program, (_, watts) in zip(programs, loads):
            assert collection[program.name].lighting_W_per_m2 == watts


def test_to_add_a_program_again_changes_nothing():
    programs = [_program("Office", 10.0), _program("Office", 20.0)]
    collection = PhiusNonResProgramCollection()
    for program in programs + programs:
        collection.add_program(program)

    assert [program.name for program in programs] == ["Office", "Office (2)"]
    assert list(collection.programs) == programs

    # -- The generated name is still free for a program which has it as its own name
    programs.append(_program("Office (2)", 5.0))
    collection.add_program(programs[-1])
    assert [program.name for program in programs] == ["Office", "Office (3)", "Office (2)"]
    assert [collection[program.name] for program in programs] == programs
