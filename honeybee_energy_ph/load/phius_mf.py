# -*- Python Version: 2.7 -*-
# -*- coding: utf-8 -*-

"""Classes for calculating Phius Multifamily Elec. Energy as per Phius Multifamily Calculator (v4.2)"""

try:
    from typing import Any, ValuesView
except ImportError:
    pass  # IronPython 2.7

try:
    from honeybee.room import Room
except ImportError as e:
    raise ImportError("Failed to import honeybee: {}".format(e))

try:
    from honeybee_energy.load import equipment
    from honeybee_energy.properties.room import RoomEnergyProperties
    from honeybee_energy.schedule import ruleset
except ImportError as e:
    raise ImportError("Failed to import honeybee_energy: {}".format(e))

try:
    from honeybee_energy_ph.dwellings import total_dwelling_count
    from honeybee_energy_ph.load import phius_residential
except ImportError as e:
    raise ImportError("Failed to import honeybee_energy_ph: {}".format(e))

try:
    from honeybee_ph import space
except ImportError as e:
    raise ImportError("Failed to import honeybee_ph: {}".format(e))

try:
    from ph_units.converter import convert
except ImportError as e:
    raise ImportError("Failed to import ph_units: {}".format(e))


class PhiusResidentialStory(object):
    """One residential story in the Phius Multifamily Calculator (v4.2).

    Computes per-story MEL, lighting, and occupancy totals from a list
    of Honeybee Rooms assigned to the same story.

    Attributes:
        story_number (str): Zero-padded story number string.
        total_floor_area_ft2 (float): Weighted floor area in ft2.
        total_number_dwellings (int): Count of dwelling units on this story.
        total_number_bedrooms (int): Count of bedrooms on this story.
        design_occupancy (float): PH design occupancy (number of people).
        mel (float): Annual miscellaneous electrical load (kWh).
        lighting_int (float): Annual interior lighting load (kWh).
        lighting_ext (float): Annual exterior lighting load (kWh).
        lighting_garage (float): Annual garage lighting load (kWh).
    """

    LIGHTING_INT_HE_FRAC = 1.0
    LIGHTING_EXT_HE_FRAC = 1.0
    LIGHTING_GARAGE_HE_FRAC = 1.0

    def __init__(self, _hb_rooms, _area_unit):
        # type: (list[Room], str) -> None

        try:
            self.story_number = _hb_rooms[0].story
        except:
            self.story_number = 1

        self.total_floor_area_ft2 = self.calc_story_floor_area_ft2(_hb_rooms, _area_unit)
        self.total_number_dwellings = self.calc_num_dwellings(_hb_rooms)
        self.total_number_bedrooms = self.calc_story_bedrooms(_hb_rooms)

        self.design_occupancy = self.calc_passive_house_occupancy(_hb_rooms)
        self.mel = phius_residential.misc_electrical(
            self.total_number_bedrooms, self.total_floor_area_ft2, self.total_number_dwellings
        )
        self.lighting_int = phius_residential.lighting_interior(
            self.total_floor_area_ft2, self.LIGHTING_INT_HE_FRAC, self.total_number_dwellings
        )
        self.lighting_ext = phius_residential.lighting_exterior(
            self.total_floor_area_ft2, self.LIGHTING_EXT_HE_FRAC, self.total_number_dwellings
        )
        self.lighting_garage = phius_residential.lighting_garage(
            self.LIGHTING_GARAGE_HE_FRAC, self.total_number_dwellings
        )

    @property
    def story_number(self):
        # type: () -> str
        """Return the story number."""
        return str(self._story_number)

    @story_number.setter
    def story_number(self, value):
        # type: (Any) -> None
        """Set the story number."""
        # -- If the input is a single integer value, enforce padding
        try:
            self._story_number = "{:03d}".format(int(value))
        except ValueError:
            self._story_number = str(value)

    def calc_story_floor_area_ft2(self, _hb_rooms, _area_unit):
        # type: (list[Room], str) -> float
        area = sum(space.weighted_floor_area for rm in _hb_rooms for space in getattr(rm.properties, "ph").spaces)
        area_ft2 = convert(area, _area_unit, "FT2")
        if area_ft2 is None:
            raise ValueError("Error: Failed to convert '{}' floor area from {} to FT2".format(area, _area_unit))
        return area_ft2

    def calc_story_bedrooms(self, _hb_rooms):
        # type: (list[Room]) -> int
        return sum(getattr(rm.properties, "energy").people.properties.ph.number_bedrooms for rm in _hb_rooms)

    def calc_passive_house_occupancy(self, _hb_rooms):
        # type: (list[Room]) -> float
        return sum(getattr(rm.properties, "energy").people.properties.ph.number_people for rm in _hb_rooms)

    def calc_num_dwellings(self, _hb_rooms):
        # type: (list[Room]) -> int
        return total_dwelling_count(_hb_rooms)

    def __lt__(self, other):
        # type: (PhiusResidentialStory) -> bool
        return self.story_number < other.story_number

    def __eq__(self, other):
        # type: (PhiusResidentialStory) -> bool
        return self.story_number == other.story_number

    def __str__(self):
        return "{}(total_floor_area_ft2={}, total_number_dwellings={}, total_number_bedrooms={})".format(
            self.__class__.__name__,
            self.total_floor_area_ft2,
            self.total_number_dwellings,
            self.total_number_bedrooms,
        )

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


# -----------------------------------------------------------------------------
# -- Non-Res


def _workbook_name(_name):
    # type: (str) -> str
    # -- Each comma in a row starts a new column. Quotes around the name only help if the rows are read as a CSV.
    return str(_name).replace(",", ";")


class PhiusNonResProgram(object):
    """A Phius non-residential program type with lighting and MEL intensities.

    Attributes:
        name (str): Program type name.
        usage_days_yr (int): Annual usage days. Default: 365.
        operating_hours_day (float): Daily operating hours.
        lighting_W_per_m2 (float): Lighting power density (W/m2).
        mel_kWh_m2_yr (float): Annual MEL energy intensity (kWh/m2/yr).
        mel_w_m2 (float): MEL power density (W/m2).
    """

    def __init__(self):
        self.name = "__unnamed_nonres_program__"
        self.usage_days_yr = 365
        self.operating_hours_day = 0.0
        self.lighting_W_per_m2 = 0.0
        self.mel_kWh_m2_yr = 0.0
        self.mel_w_m2 = 0.0

    @property
    def lighting_W_per_ft2(self):
        # type: () -> float
        """Lighting power density converted to W/ft2."""
        return self.lighting_W_per_m2 * 0.09290304

    @property
    def mel_kWh_ft2_yr(self):
        # type: () -> float
        """Annual MEL energy intensity converted to kWh/ft2/yr."""
        return self.mel_kWh_m2_yr * 0.09290304

    def has_same_loads(self, _other, _tolerance=1e-6):
        # type: (PhiusNonResProgram, float) -> bool
        """Return True if the other program has the same values in its Phius MF Calculator program row.

        The names are not compared. The MEL power density (mel_w_m2) is not compared either: it is
        not in the program row, and each room row has its own.

        Arguments:
        ----------
            * _other (PhiusNonResProgram): The program to compare with.
            * _tolerance (float): The relative difference to ignore, for rounding. Default: 1e-6.

        Returns:
        --------
            * bool: True if all the values are the same.
        """
        for attr_name in ("usage_days_yr", "operating_hours_day", "lighting_W_per_m2", "mel_kWh_m2_yr"):
            a, b = getattr(self, attr_name), getattr(_other, attr_name)
            if abs(a - b) > _tolerance * max(abs(a), abs(b)):
                return False
        return True

    def to_phius_mf_workbook(self):
        # type: () -> str
        """Return the five Phius MF Calculator columns with commas in the program name replaced by semicolons."""
        return ",".join(
            [
                _workbook_name(self.name),
                str(self.usage_days_yr),
                str(self.operating_hours_day),
                str(self.lighting_W_per_ft2),
                str(self.mel_kWh_ft2_yr),
            ]
        )

    @classmethod
    def from_hb_room(cls, _hb_room):
        # type: (Room) -> PhiusNonResProgram
        """Returns a new PhiusNonResProgram object with attributes based on an HBE-Room.

        A Room without a Lighting or Electric Equipment load, such as a shaft or an attic, gets 0
        for the values of that load.

        Arguments:
        ----------
            * _hb_room (Room): The HB-Room to get the program and loads from.

        Returns:
        --------
            * PhiusNonResProgram: The program, with the loads of the HB-Room.

        Raises:
        -------
            * ValueError: If the schedule of a load is not a ScheduleRuleset.
        """
        obj = cls()

        # -- type Alias
        rm_prop_energy = getattr(_hb_room.properties, "energy")  # type: RoomEnergyProperties

        obj.name = rm_prop_energy.program_type.display_name
        if rm_prop_energy.lighting is None:
            obj.operating_hours_day = 0.0
            obj.lighting_W_per_m2 = 0.0
        else:
            if not isinstance(rm_prop_energy.lighting.schedule, ruleset.ScheduleRuleset):
                raise ValueError(
                    "Error: Room Lighting Schedule must be a ScheduleRuleset object."
                    "The Lighting Schedule {} from room {} is of type {} which is not compatible wth Honeybee-PH".format(
                        rm_prop_energy.lighting.schedule.display_name,
                        _hb_room.display_name,
                        type(rm_prop_energy.lighting.schedule),
                    )
                )
            obj.operating_hours_day = obj._operating_hours_day_from_hb_schedule(rm_prop_energy.lighting.schedule)
            obj.lighting_W_per_m2 = rm_prop_energy.lighting.watts_per_area

        if rm_prop_energy.electric_equipment is None:
            obj.mel_kWh_m2_yr = 0.0
            obj.mel_w_m2 = 0.0
        else:
            obj.mel_kWh_m2_yr = obj._calc_mel_kWh_per_m2_from_hb_elec(rm_prop_energy.electric_equipment)
            obj.mel_w_m2 = rm_prop_energy.electric_equipment.watts_per_area

        return obj

    def _calc_mel_kWh_per_m2_from_hb_elec(self, _hb_elec_equip):
        # type: (equipment.ElectricEquipment) -> float
        """Returns the total Elec. Equip kWh for an HBE-Electric-Equipment object."""

        # -- Calc annual full-load hours
        if not isinstance(_hb_elec_equip.schedule, ruleset.ScheduleRuleset):
            raise ValueError(
                "Error: Electric Equipment Schedule must be a ScheduleRuleset object."
                "The Electric Equipment Schedule {} is of type {} which is not compatible wth Honeybee-PH".format(
                    _hb_elec_equip.schedule.display_name, type(_hb_elec_equip.schedule)
                )
            )
        annual_full_load_hours = sum(_hb_elec_equip.schedule.values())

        # -- Calc total usage in kWh
        return (_hb_elec_equip.watts_per_area * annual_full_load_hours) / 1000

    def _operating_hours_day_from_hb_schedule(self, _hb_lght_sched):
        # type: (ruleset.ScheduleRuleset) -> float
        """Return a daily operating period (num. hours) from an HB-Lighting-Schedule"""
        operating_frac = sum(_hb_lght_sched.values()) / len(_hb_lght_sched.values())
        return operating_frac * 24

    def __str__(self):
        return "{}(name={})".format(self.__class__.__name__, self.name)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class PhiusNonResProgramCollection(object):
    """Collection of Phius Non-Res Program Types."""

    def __init__(self):
        self._collection = {}
        # -- The programs with a generated name, by that name: (the original name, [the programs])
        self._renamed = {}  # type: dict[str, tuple[str, list[PhiusNonResProgram]]]

    def add_program(self, _program, _key=None):
        # type: (PhiusNonResProgram, str | None) -> None
        """Adds a new PhiusNonResProgram to the collection.

        The Phius MF Calculator finds the loads of a room by the name of its program. If the name is
        already used by a program with different loads, the program which is added is RENAMED to the
        first free name: 'Office (2)', 'Office (3)', ... A program with a comma in its name is RENAMED too,
        because a comma starts a new column: 'Office, North' to 'Office; North'. A program which has such
        a name of its own keeps it: the renamed programs then get the next free name. So write the room
        rows after all the programs are added.

        Arguments:
        ----------
            * _program (PhiusNonResProgram): The program to add. Its name may change.
            * _key (str | None): Optional key to store the program with. The program then replaces any
                program with that key, and is not renamed. Default: None (use the program name).
        """
        if _key:
            self._collection[_key] = _program
            return

        original_name = _program.name
        if original_name in self._renamed and _program in self._renamed[original_name][1]:
            return  # -- Already added, and renamed

        # -- Treat a name with replaced commas as generated. A program actually named
        # -- 'Office; North' keeps that name even if 'Office, North' was added first.
        workbook_name = _workbook_name(original_name)
        original_name_owner = self._collection.get(original_name)
        if workbook_name == original_name and (
            original_name_owner is None or original_name_owner.has_same_loads(_program)
        ):
            self._collection.setdefault(original_name, _program)
            self._renamed.pop(original_name, None)  # -- From now on it is the name of a real program
            return

        if original_name in self._renamed:
            # -- The name was generated for other programs. Take it back, and give them a new one.
            other_name, other_programs = self._renamed.pop(original_name)
            self._collection[original_name] = _program
            for program in other_programs:
                program.name = other_name
                self.add_program(program)
            return

        number = 2
        name = workbook_name
        while name in self._collection and not self._collection[name].has_same_loads(_program):
            name = "{} ({})".format(workbook_name, number)
            number += 1

        _program.name = name
        if name not in self._collection:
            self._collection[name] = _program
            self._renamed[name] = (original_name, [_program])
        elif name in self._renamed:
            self._renamed[name][1].append(_program)

    @property
    def programs(self):
        # type: () -> ValuesView[PhiusNonResProgram]
        """Returns a ValuesView of the PhiusNonResPrograms in the collection dict."""
        return self._collection.values()

    def __getitem__(self, key):
        # type: (str) -> PhiusNonResProgram
        return self._collection[key]

    def to_phius_mf_workbook(self):
        # type: () -> list[str]
        """Returns a text block formatted to match the Phius MF Calculator."""
        return [prog.to_phius_mf_workbook() for prog in self.programs]


class PhiusNonResRoom(object):
    """A single non-residential space for the Phius MF Calculator.

    Attributes:
        multiplier (int): Space multiplier. Default: 1.
        occupancy_sensor (str): Occupancy sensor flag ("Y"/"N"). Default: "N".
        name (str): Space name.
        reference_floor_area_m2 (float): Reference floor area (m2).
        misc_mel (float): Additional miscellaneous MEL (kWh/yr).
        program_type (PhiusNonResProgram): The assigned program type.
    """

    def __init__(self):
        self.multiplier = 1
        self.occupancy_sensor = "N"
        self.name = "_unnamed_phius_nonres_room"
        self.reference_floor_area_m2 = 0.0
        self.misc_mel = 0.0  # kWh/yr
        self.program_type = PhiusNonResProgram()

    @property
    def reference_floor_area_ft2(self):
        # type: () -> float
        """Reference floor area converted to ft2."""
        return self.reference_floor_area_m2 * 10.7639

    @property
    def mel_kWh_yr(self):
        # type: () -> float
        """Annual MEL energy (kWh) excluding miscellaneous MEL."""
        return self.reference_floor_area_m2 * self.program_type.mel_kWh_m2_yr

    @property
    def mel_w_m2(self):
        # type: () -> float
        """MEL power density from the assigned program type (W/m2)."""
        return self.program_type.mel_w_m2

    @property
    def total_mel_kWh(self):
        # type: () -> float
        """Annual MEL energy (kWh) including miscellaneous MEL."""
        return self.mel_kWh_yr + self.misc_mel

    @property
    def total_lighting_kWh(self):
        # type: () -> float
        """Annual lighting energy (kWh)."""
        return (
            self.program_type.usage_days_yr
            * self.program_type.operating_hours_day
            * self.program_type.lighting_W_per_m2
            * self.reference_floor_area_m2
        ) / 1000

    def to_phius_mf_workbook(self):
        # type: () -> str
        """Return the eight Phius MF Calculator columns with commas in both names replaced by semicolons."""
        return ",".join(
            [
                _workbook_name(self.program_type.name),
                "",  # Blank
                "",  # Number
                _workbook_name(self.name),
                str(self.occupancy_sensor),
                str(self.multiplier),
                str(self.reference_floor_area_ft2),
                str(self.mel_w_m2),
            ]
        )

    def to_phius_mf_workbook_results(self):
        return ",".join(
            [
                str(self.program_type.lighting_W_per_ft2),
                str(self.program_type.usage_days_yr),
                str(self.program_type.operating_hours_day),
                str(self.program_type.mel_kWh_ft2_yr),
                str(self.total_lighting_kWh),
                str(self.mel_kWh_yr),
            ]
        )

    @classmethod
    def from_ph_space(cls, _ph_space, _area_unit):
        # type: (space.Space, str) -> PhiusNonResRoom
        """Returns a new PhiusNonResSpace with properties based on a PH-Space."""
        obj = cls()

        obj.name = _ph_space.full_name
        obj.reference_floor_area_m2 = convert(_ph_space.weighted_net_floor_area, _area_unit, "M2") or 0.0
        if _ph_space.host is not None:
            obj.program_type = PhiusNonResProgram.from_hb_room(_ph_space.host)

        return obj

    def __str__(self):
        return "{}(name={}, program_type={}," "misc_mel={}, ref_floor_area={}m2)".format(
            self.__class__.__name__,
            self.name,
            self.program_type,
            self.misc_mel,
            self.reference_floor_area_m2,
        )

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)
