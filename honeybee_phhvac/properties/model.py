# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-PH-HVAC Model Properties."""

try:
    from typing import Any, Callable, Dict, List, Optional, Tuple
except ImportError:
    pass  # Python 2.7

try:
    from itertools import izip as zip  # type: ignore
except ImportError:
    pass  # Python3

try:
    from honeybee import extensionutil, model
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_phhvac.heat_pumps import PhHeatPumpSystemBuilder
    from honeybee_phhvac.heating import PhHeatingSystemBuilder
    from honeybee_phhvac.hot_water_system import PhHotWaterSystem, distinct_hot_water_systems
    from honeybee_phhvac.renewable_devices import PhRenewableEnergyDeviceBuilder
    from honeybee_phhvac.supportive_device import PhSupportiveDevice
    from honeybee_phhvac.ventilation import PhExhaustDeviceBuilder, PhVentilationSystem, distinct_ventilation_systems
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_phhvac:\n\t{}".format(e))

try:
    from honeybee_ph.properties.model import check_links_have_their_model_extension
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))


# -- The Model 'ph_hvac' layout. 2 stores each Ventilation and Hot Water System once at the Model
# -- level and links each HB Room to it by identifier. The other HVAC categories are still written
# -- on each HB Room until their own phases. Files without the key are v1.
REGISTRY_VERSION = 2

try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


class _SharedSystemCategory(object):
    """How one kind of shared system (one per HB Room, at most) is stored in an HB Model dict."""

    def __init__(self, kind, registry_key, link_key, inline_key, system_class, distinct, legacy_copies=False):
        # type: (str, str, str, str, type, Callable, bool) -> None
        self.kind = kind  # -- The name in messages, such as 'Hot Water System'
        self.registry_key = registry_key  # -- The Model's list of definitions (v2)
        self.link_key = link_key  # -- Each abridged HB Room's link (v2)
        self.inline_key = inline_key  # -- Each HB Room's embedded system (v1, and standalone HB Rooms)
        self.system_class = system_class
        self.distinct = distinct  # -- distinct_*_systems: refuses two different systems under one identifier
        # -- v1 copied the system with a new identifier on every HB Room copy (Hot Water only).
        self.legacy_copies = legacy_copies


VENTILATION_SYSTEMS = _SharedSystemCategory(
    "Ventilation System",
    "ventilation_systems",
    "ventilation_system_id",
    "ventilation_system",
    PhVentilationSystem,
    distinct_ventilation_systems,
)
HOT_WATER_SYSTEMS = _SharedSystemCategory(
    "Hot Water System",
    "hot_water_systems",
    "hot_water_system_id",
    "hot_water_system",
    PhHotWaterSystem,
    distinct_hot_water_systems,
    legacy_copies=True,
)
SHARED_SYSTEM_CATEGORIES = (VENTILATION_SYSTEMS, HOT_WATER_SYSTEMS)


class ModelPhHvacProperties(object):
    def __init__(self, _host):
        # type: (Optional[model.Model]) -> None
        self._host = _host

    @property
    def host(self):
        # type: () -> Optional[model.Model]
        return self._host

    def __copy__(self, new_host=None):
        # type: (Any) -> ModelPhHvacProperties
        _host = new_host or self._host
        new_properties_obj = ModelPhHvacProperties(_host)
        return new_properties_obj

    def duplicate(self, new_host=None):
        # type: (Any) -> ModelPhHvacProperties
        return self.__copy__(new_host=new_host)

    @property
    def ventilation_systems(self):
        # type: () -> List[PhVentilationSystem]
        """Every distinct Ventilation System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different systems share an identifier.
        """
        sources = []
        for hb_room in self.host.rooms if self.host else ():
            room_hvac = getattr(hb_room.properties, "ph_hvac", None)
            if room_hvac is not None:
                sources.append(("HB Room '{}'".format(hb_room.display_name), room_hvac.ventilation_system))
        return distinct_ventilation_systems(sources)

    @property
    def hot_water_systems(self):
        # type: () -> List[PhHotWaterSystem]
        """Every distinct Hot Water System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different systems share an identifier.
        """
        sources = []
        for hb_room in self.host.rooms if self.host else ():
            room_hvac = getattr(hb_room.properties, "ph_hvac", None)
            if room_hvac is not None:
                sources.append(("HB Room '{}'".format(hb_room.display_name), room_hvac.hot_water_system))
        return distinct_hot_water_systems(sources)

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]
        d = {}
        if abridged == False:
            d["type"] = "ModelPhHvacProperties"
        else:
            d["type"] = "ModelPhHvacPropertiesAbridged"
        # -- Each Ventilation and Hot Water System is written once, in full whatever 'abridged' is.
        # -- Each HB Room has a 'ventilation_system_id' and a 'hot_water_system_id'.
        d["registry_version"] = REGISTRY_VERSION
        d["ventilation_systems"] = [sys.to_dict() for sys in self.ventilation_systems]
        d["hot_water_systems"] = [sys.to_dict() for sys in self.hot_water_systems]
        return {"ph_hvac": d}

    @classmethod
    def from_dict(cls, _dict, host):
        # type: (dict[str, Any], Any) -> ModelPhHvacProperties
        if _dict["type"] not in ("ModelPhHvacProperties", "ModelPhHvacPropertiesAbridged"):
            raise ValueError(
                "Expected ModelPhHvacProperties or ModelPhHvacPropertiesAbridged. Got {}.".format(_dict["type"])
            )
        new_prop = cls(host)
        return new_prop

    @staticmethod
    def _build_mechanical_devices_from_dict(data):
        # type: (list[dict]) -> dict[str, dict[str, Any]]
        """Return a dict of the mechanical systems each HB Room embeds, keyed by system-type then identifier.

        v1 HB Rooms embed every system. In a v2 file the Ventilation and Hot Water Systems
        are read from the Model instead (see load_room_systems_from_dict).
        """

        mechanical_systems = {
            "ventilation_systems": {},
            "heating_systems": {},
            "heat_pump_systems": {},
            "exhaust_vent_devices": {},
            "supportive_devices": {},
            "renewable_devices": {},
            "hot_water_systems": {},
        }

        for category in SHARED_SYSTEM_CATEGORIES:
            embedded = [(d or {}).get(category.inline_key) for d in data]
            systems = [category.system_class.from_dict(d) for d in embedded if d]
            sources = [("HB Room {} in the file".format(i), sys) for i, sys in enumerate(systems)]
            # -- Copies of one identifier must agree once loaded. The exporter's 'id_num' is ignored.
            for sys in category.distinct(sources):
                mechanical_systems[category.registry_key][sys.identifier] = sys

        for room_dict in data:
            room_dict = room_dict or {}
            for d in room_dict.get("heating_systems", []):
                mechanical_systems["heating_systems"][d["identifier"]] = PhHeatingSystemBuilder.from_dict(d)

            for d in room_dict.get("heat_pump_systems", []):
                mechanical_systems["heat_pump_systems"][d["identifier"]] = PhHeatPumpSystemBuilder.from_dict(d)

            for d in room_dict.get("supportive_devices", []):
                mechanical_systems["supportive_devices"][d["identifier"]] = PhSupportiveDevice.from_dict(d)

            for d in room_dict.get("exhaust_vent_devices", []):
                mechanical_systems["exhaust_vent_devices"][d["identifier"]] = PhExhaustDeviceBuilder.from_dict(d)

            for d in room_dict.get("renewable_devices", []):
                mechanical_systems["renewable_devices"][d["identifier"]] = PhRenewableEnergyDeviceBuilder.from_dict(d)

        return mechanical_systems

    @staticmethod
    def load_properties_from_dict(data):
        # type: (Dict[str, Dict]) -> None
        """Load the ModelPhHvacProperties attributes from an HB-Model dictionary as Python objects.

        Loaded objects include: None

        The function is called when re-serializing an HB-Model object from a
        dictionary. It will load honeybee_ph entities as Python objects and returns
        a tuple of dictionaries with all the de-serialized Honeybee-PH objects.

        Arguments:
        ----------
            data: A dictionary representation of an entire honeybee-core Model.
                 Note that this dictionary must have ModelPhProperties
                in order for this method to successfully apply the .ph properties.

                Note: data is an HB-Model dict and .keys() will include:
                [
                    'display_name', 'identifier', 'tolerance',
                    'angle_tolerance', 'rooms', 'type', 'version',
                    'units', 'orphaned_shades', 'properties'
                ]
        """
        assert "ph_hvac" in data["properties"], "Error: HB-Model Dictionary possesses no ModelPhHvacProperties?"

        return None

    @staticmethod
    def load_room_systems_from_dict(category, hvac_dict, room_hvac_dicts):
        # type: (_SharedSystemCategory, Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Any]
        """Return the shared system of one category for each HB Room in a Model 'ph_hvac' dict, in HB Room order.

        A v2 file ('registry_version': 2) defines each system once in the Model's list (such as
        'hot_water_systems') and links each HB Room by identifier (such as 'hot_water_system_id',
        null for none). A v1 file embeds a full system on each HB Room. Either way each identifier
        becomes one read-only system shared by the HB Rooms that link to it.

        Arguments:
        ----------
            * category (_SharedSystemCategory): VENTILATION_SYSTEMS or HOT_WATER_SYSTEMS.
            * hvac_dict (Dict[str, Any]): The Model's 'ph_hvac' properties dict.
            * room_hvac_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph_hvac'
                properties dict, or None.

        Returns:
        --------
            * List[Any]: One system per HB Room, None for no system.
        """
        if _registry_version(hvac_dict) is None:
            if category.registry_key in hvac_dict:
                raise ValueError("This HB Model has Model {}s but no 'registry_version'.".format(category.kind))
            systems = _v1_systems(category, room_hvac_dicts)
        else:
            systems = _v2_systems(category, hvac_dict, room_hvac_dicts)
        shared = {}  # type: Dict[str, Any]
        for sys in systems:
            if sys is not None and sys.identifier not in shared:
                shared[sys.identifier] = sys.as_read_only()
        return [shared[sys.identifier] if sys is not None else None for sys in systems]

    @classmethod
    def load_room_ventilation_systems_from_dict(cls, hvac_dict, room_hvac_dicts):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Optional[PhVentilationSystem]]
        """Return the Ventilation System of each HB Room in a Model 'ph_hvac' dict (see load_room_systems_from_dict)."""
        return cls.load_room_systems_from_dict(VENTILATION_SYSTEMS, hvac_dict, room_hvac_dicts)

    @classmethod
    def load_room_hot_water_systems_from_dict(cls, hvac_dict, room_hvac_dicts):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Optional[PhHotWaterSystem]]
        """Return the Hot Water System of each HB Room in a Model 'ph_hvac' dict (see load_room_systems_from_dict).

        A v1 file may hold one physical system under several identifiers: v1 gave each copied HB
        Room a copy with a new identifier. Copies equal in all but their identifier become the first.
        """
        return cls.load_room_systems_from_dict(HOT_WATER_SYSTEMS, hvac_dict, room_hvac_dicts)

    def apply_properties_from_dict(self, data):
        # type: (Dict[str, Any]) -> None
        """Apply the ".ph_hvac" properties of a dictionary to the host Model of this object.

        This method is called when the HB-Model is de-serialized from a dict back into
        a Python object. In an 'Abridged' HBJSON file, all the property information
        is stored at the model level, not at the sub-model object level. In that case,
        this method is used to apply the right property data back onto all the sub-model
        objects (faces, rooms, apertures, etc).

        Arguments:
        ----------
            * data (dict[str, Any]): A dictionary representation of an entire honeybee-core
                Model. Note that this dictionary must have ModelPhHvacProperties
                in order for this method to successfully apply the .ph properties.

                Note: data is an HB-Model dict and .keys() will include:
                [
                    'display_name', 'identifier', 'tolerance',
                    'angle_tolerance', 'rooms', 'type', 'version',
                    'units', 'orphaned_shades', 'properties'
                ]

        Returns:
        --------
            * None
        """

        if not self.host:
            return None

        assert "ph_hvac" in data["properties"], "Error: Dictionary possesses no ModelPhHvacProperties?"
        check_links_have_their_model_extension(
            data, "ph", ("ph_bldg_segment_id", "ph_foundation_ids", "thermal_bridge_collection_id")
        )

        # -------------------------------------------------------------------------------
        # -- 1) Re-build all of the 'ModelPhHvac' objects from the HB-Model dict as python objects
        _ = self.load_properties_from_dict(data)

        # -------------------------------------------------------------------------------
        # -- 2) Collect lists of .ph_hvac property dictionaries at the sub-model level (room, face, etc)
        (
            room_ph_dicts,
            face_ph_dicts,
            shd_ph_dicts,
            ap_ph_dicts,
            dr_ph_dicts,
        ) = extensionutil.model_extension_dicts(data, "ph_hvac", [], [], [], [], [])

        # -------------------------------------------------------------------------------
        # -- 3) Re-Build all of the mechanical HVAC objects from the HB-Model dict as python objects
        hvac_dict = data["properties"]["ph_hvac"]
        rm_ventilation_systems = self.load_room_ventilation_systems_from_dict(hvac_dict, room_ph_dicts)
        rm_hot_water_systems = self.load_room_hot_water_systems_from_dict(hvac_dict, room_ph_dicts)
        mechanical_systems = self._build_mechanical_devices_from_dict(room_ph_dicts)
        for category, rm_systems in (
            (VENTILATION_SYSTEMS, rm_ventilation_systems),
            (HOT_WATER_SYSTEMS, rm_hot_water_systems),
        ):
            mechanical_systems[category.registry_key] = _systems_by_room_key(category, room_ph_dicts, rm_systems)

        # -------------------------------------------------------------------------------
        # -- Pass the Mechanical Devices to the Rooms
        for room, room_dict, vent_system, hw_system in zip(
            self.host.rooms, room_ph_dicts, rm_ventilation_systems, rm_hot_water_systems
        ):
            if not room_dict:
                continue
            ph_hvac = room.properties.ph_hvac
            # -- A v1 HB Room's own embedded copy may differ from the system it now shares, so
            # -- the shared systems are set after the per-HB Room lookup.
            ph_hvac.apply_properties_from_dict(room_dict, mechanical_systems)
            ph_hvac.set_ventilation_system(vent_system)  # -- Read-only, shared
            ph_hvac.set_hot_water_system(hw_system)  # -- Read-only, shared

        # -- Pull out all the Apertures, Faces, Shades, and Doors from the HB-Model
        apertures, faces, shades, doors = [], [], [], []
        for hb_room in self.host.rooms:
            for face in hb_room.faces:
                faces.append(face)
                for aperture in face.apertures:
                    apertures.append(aperture)

        for face, face_dict in zip(faces, face_ph_dicts):
            face.properties.ph_hvac.apply_properties_from_dict(face_dict)

        for aperture, ap_dict in zip(apertures, ap_ph_dicts):
            aperture.properties.ph_hvac.apply_properties_from_dict(ap_dict)

        for shade, ap_dict in zip(shades, shd_ph_dicts):
            shade.properties.ph_hvac.apply_properties_from_dict(ap_dict)

        for door, ap_dict in zip(doors, dr_ph_dicts):
            door.properties.ph_hvac.apply_properties_from_dict(ap_dict)


def _registry_version(hvac_dict):
    # type: (Dict[str, Any]) -> Optional[int]
    """Return the Model's 'ph_hvac' 'registry_version', None for a v1 file. Raise for a version this reader does not know."""
    version = hvac_dict.get("registry_version")
    if version is not None and version != REGISTRY_VERSION:
        raise ValueError(
            "This HB Model was written with Honeybee-PH-HVAC registry version {!r}. This version of "
            "Honeybee-PH reads versions 1 to {}. Update Honeybee-PH.".format(version, REGISTRY_VERSION)
        )
    return version


def _systems_by_room_key(category, room_hvac_dicts, rm_systems):
    # type: (_SharedSystemCategory, List[Optional[Dict[str, Any]]], List[Optional[Any]]) -> Dict[str, Any]
    """Map the identifier each HB Room dict names (its link, or its v1 embedded copy's) to its loaded system.

    A merged v1 copy (see _merge_legacy_copies) is reached by the identifier its HB Room still names.
    """
    by_key = {}  # type: Dict[str, Any]
    for rm_dict, system in zip(room_hvac_dicts, rm_systems):
        if system is None:
            continue
        rm_dict = rm_dict or {}
        key = rm_dict.get(category.link_key) or (rm_dict.get(category.inline_key) or {}).get("identifier")
        by_key[key or system.identifier] = system
    return by_key


def _v1_systems(category, room_hvac_dicts):
    # type: (_SharedSystemCategory, List[Optional[Dict[str, Any]]]) -> List[Optional[Any]]
    """Read the full system each v1 HB Room embeds. Copies of one identifier must agree, once loaded."""
    systems = []  # type: List[Optional[Any]]
    sources = []
    for i, rm_dict in enumerate(room_hvac_dicts):
        rm_dict = rm_dict or {}
        if category.link_key in rm_dict:
            raise ValueError("This HB Model has HB Room {} links but no 'registry_version'.".format(category.kind))
        sys_dict = rm_dict.get(category.inline_key)
        # -- Compare loaded systems, so copies that differ only in omitted legacy defaults agree.
        system = category.system_class.from_dict(sys_dict) if sys_dict else None
        systems.append(system)
        sources.append(("HB Room {} in the file".format(i), system))
    distinct = category.distinct(sources)  # -- Refuses different copies under one identifier
    if category.legacy_copies:
        systems = _merge_legacy_copies(systems, distinct)
    return systems


def _merge_legacy_copies(systems, distinct):
    # type: (List[Optional[Any]], List[Any]) -> List[Optional[Any]]
    """Replace each system equal to an earlier one in all but its identifier with that earlier one.

    v1 gave every copied HB Room (Room.duplicate, Model.duplicate and the components built on
    them) a copy of its Hot Water System with a new identifier and the same tanks, heaters and
    pipes, so one installation was saved under one identifier per HB Room.
    """
    firsts = []  # type: List[Tuple[Dict[str, Any], Any]]
    replacement = {}  # type: Dict[str, Any]
    for system in distinct:
        content = system.durable_dict()
        content.pop("identifier", None)
        match = next((first for first_content, first in firsts if first_content == content), None)
        if match is None:
            firsts.append((content, system))
        replacement[system.identifier] = match or system
    return [replacement[s.identifier] if s is not None else None for s in systems]


def _v2_systems(category, hvac_dict, room_hvac_dicts):
    # type: (_SharedSystemCategory, Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Optional[Any]]
    """Resolve each HB Room's link against the Model's definitions of one category."""
    kind = category.kind
    definition_dicts = hvac_dict.get(category.registry_key, [])
    if not isinstance(definition_dicts, list):
        raise ValueError(
            "The HB Model's '{}' must be a list. Got: {!r}.".format(category.registry_key, definition_dicts)
        )
    definitions = {}  # type: Dict[str, Any]
    for sys_dict in definition_dicts:
        raw_id = sys_dict.get("identifier") if isinstance(sys_dict, dict) else None
        if not raw_id or not isinstance(raw_id, _TEXT):
            raise ValueError("The HB Model defines a {} whose identifier is not text: {!r}.".format(kind, raw_id))
        if raw_id in definitions:
            raise ValueError("The HB Model defines {} {!r} twice.".format(kind, raw_id))
        definitions[raw_id] = category.system_class.from_dict(sys_dict)
    category.distinct(("the HB Model", s) for s in definitions.values())  # -- Checks each one's children

    systems = []  # type: List[Optional[Any]]
    used = set()
    for rm_dict in room_hvac_dicts:
        if rm_dict is None:  # -- An HB Room without PH-HVAC properties
            systems.append(None)
            continue
        if not isinstance(rm_dict, dict):
            raise ValueError("An HB Room's 'ph_hvac' properties must be a dict. Got: {!r}.".format(rm_dict))
        if category.inline_key in rm_dict:
            raise ValueError("An HB Room in an HB Model must link to its {} by '{}'.".format(kind, category.link_key))
        if category.link_key not in rm_dict:
            raise ValueError("An HB Room has no '{}' (use null for no {}).".format(category.link_key, kind))
        key = rm_dict[category.link_key]
        if key is None:
            systems.append(None)
            continue
        if not isinstance(key, _TEXT):
            raise ValueError(
                "An HB Room's '{}' must be a {} identifier or null. Got: {!r}.".format(category.link_key, kind, key)
            )
        if key not in definitions:
            raise ValueError(
                "An HB Room links to {} {!r}, which this HB Model does not define. The program that wrote "
                "the file lost it: export the HB Model again.".format(kind, key)
            )
        used.add(key)
        systems.append(definitions[key])
    unused = sorted(set(definitions) - used)
    if unused:
        raise ValueError("No HB Room uses {}s: {}.".format(kind, ", ".join(unused)))
    return systems
