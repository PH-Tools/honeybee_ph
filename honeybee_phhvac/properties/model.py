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
    from honeybee import model
except ImportError as e:
    raise ImportError("\nFailed to import honeybee:\n\t{}".format(e))

try:
    from honeybee_phhvac.heat_pumps import PhHeatPumpSystem, PhHeatPumpSystemBuilder, distinct_heat_pump_systems
    from honeybee_phhvac.heating import PhHeatingSystem, PhHeatingSystemBuilder, distinct_heating_systems
    from honeybee_phhvac.hot_water_system import (
        PhHotWaterSystem,
        distinct_hot_water_systems,
        merge_v1_hot_water_copies,
    )
    from honeybee_phhvac.properties.aperture import AperturePhHvacProperties
    from honeybee_phhvac.properties.door import DoorPhHvacProperties
    from honeybee_phhvac.properties.face import FacePhHvacProperties
    from honeybee_phhvac.properties.room import RoomPhHvacProperties
    from honeybee_phhvac.properties.shade import ShadePhHvacProperties
    from honeybee_phhvac.renewable_devices import (
        PhRenewableEnergyDevice,
        PhRenewableEnergyDeviceBuilder,
        distinct_renewable_devices,
    )
    from honeybee_phhvac.supportive_device import PhSupportiveDevice, distinct_supportive_devices
    from honeybee_phhvac.ventilation import (
        PhExhaustDeviceBuilder,
        PhVentilationSystem,
        _ExhaustVentilatorBase,
        distinct_exhaust_vent_devices,
        distinct_ventilation_systems,
    )
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_phhvac:\n\t{}".format(e))

try:
    from honeybee_ph.properties.model import (
        _collect_aligned_extension_dicts,
        _is_fresh_model_load,
        check_links_have_their_model_extension,
    )
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))

try:
    from honeybee_ph_utils.format_version import FORMAT_VERSION, read_format_version
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


class _SharedSystemCategory(object):
    """How one kind of shared system or device is stored in an HB Model dict.

    An HB Room has at most one system of a category, or with 'many' any number of them
    (its link and its embedded copies are then lists).
    """

    def __init__(
        self,
        kind,
        registry_key,
        link_key,
        inline_key,
        system_class,
        distinct,
        merge_v1_copies=None,
        many=False,
        from_dict=None,
    ):
        # type: (str, str, str, str, type, Callable, Optional[Callable], bool, Optional[Callable]) -> None
        self.kind = kind  # -- The name in messages, such as 'Hot Water System'
        self.registry_key = registry_key  # -- The Model's list of definitions (v2)
        self.link_key = link_key  # -- Each abridged HB Room's link, or list of links (v2)
        # -- Each HB Room's embedded system(s) (v1, and standalone HB Rooms), and its 'ph_hvac' attribute
        self.inline_key = inline_key
        self.system_class = system_class
        self.from_dict = from_dict or system_class.from_dict  # -- Builds one from its dict
        self.many = many  # -- Any number per HB Room, rather than at most one
        self.distinct = distinct  # -- distinct_*: refuses two different systems under one identifier
        # -- Repairs a v1 defect that saved one installation under several identifiers, or None.
        self.merge_v1_copies = merge_v1_copies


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
    merge_v1_hot_water_copies,
)
RENEWABLE_DEVICES = _SharedSystemCategory(
    "Renewable Energy Device",
    "renewable_devices",
    "renewable_device_ids",
    "renewable_devices",
    PhRenewableEnergyDevice,
    distinct_renewable_devices,
    many=True,
    from_dict=PhRenewableEnergyDeviceBuilder.from_dict,
)
SUPPORTIVE_DEVICES = _SharedSystemCategory(
    "Supportive Device",
    "supportive_devices",
    "supportive_device_ids",
    "supportive_devices",
    PhSupportiveDevice,
    distinct_supportive_devices,
    many=True,
)
EXHAUST_VENT_DEVICES = _SharedSystemCategory(
    "Exhaust Ventilator",
    "exhaust_vent_devices",
    "exhaust_vent_device_ids",
    "exhaust_vent_devices",
    _ExhaustVentilatorBase,
    distinct_exhaust_vent_devices,
    many=True,
    from_dict=PhExhaustDeviceBuilder.from_dict,
)
HEATING_SYSTEMS = _SharedSystemCategory(
    "Heating System",
    "heating_systems",
    "heating_system_ids",
    "heating_systems",
    PhHeatingSystem,
    distinct_heating_systems,
    many=True,
    from_dict=PhHeatingSystemBuilder.from_dict,
)
HEAT_PUMP_SYSTEMS = _SharedSystemCategory(
    "Heat Pump System",
    "heat_pump_systems",
    "heat_pump_system_ids",
    "heat_pump_systems",
    PhHeatPumpSystem,
    distinct_heat_pump_systems,
    many=True,
    from_dict=PhHeatPumpSystemBuilder.from_dict,
)
SHARED_SYSTEM_CATEGORIES = (
    VENTILATION_SYSTEMS,
    HOT_WATER_SYSTEMS,
    RENEWABLE_DEVICES,
    SUPPORTIVE_DEVICES,
    EXHAUST_VENT_DEVICES,
    HEATING_SYSTEMS,
    HEAT_PUMP_SYSTEMS,
)


_VALID_MODEL_HVAC_PROP_TYPES = ("ModelPhHvacProperties", "ModelPhHvacPropertiesAbridged")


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

    def _distinct(self, category):
        # type: (_SharedSystemCategory) -> List[Any]
        """Return every distinct system or device of a category serving the Model's HB Rooms, in first-use order."""
        sources = []
        for hb_room in self.host.rooms if self.host else ():
            room_hvac = getattr(hb_room.properties, "ph_hvac", None)
            if room_hvac is None:
                continue
            held = getattr(room_hvac, category.inline_key)
            name = "HB Room '{}'".format(hb_room.display_name)
            sources.extend((name, item) for item in (sorted(held) if category.many else [held]))
        return category.distinct(sources)

    @property
    def ventilation_systems(self):
        # type: () -> List[PhVentilationSystem]
        """Every distinct Ventilation System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(VENTILATION_SYSTEMS)

    @property
    def hot_water_systems(self):
        # type: () -> List[PhHotWaterSystem]
        """Every distinct Hot Water System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(HOT_WATER_SYSTEMS)

    @property
    def renewable_devices(self):
        # type: () -> List[PhRenewableEnergyDevice]
        """Every distinct Renewable Energy Device (PV array) serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(RENEWABLE_DEVICES)

    @property
    def supportive_devices(self):
        # type: () -> List[PhSupportiveDevice]
        """Every distinct Supportive Device serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(SUPPORTIVE_DEVICES)

    @property
    def exhaust_vent_devices(self):
        # type: () -> List[_ExhaustVentilatorBase]
        """Every distinct Exhaust Ventilator serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(EXHAUST_VENT_DEVICES)

    @property
    def heating_systems(self):
        # type: () -> List[PhHeatingSystem]
        """Every distinct Heating System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier. Heat pumps are not included.
        """
        return self._distinct(HEATING_SYSTEMS)

    @property
    def heat_pump_systems(self):
        # type: () -> List[PhHeatPumpSystem]
        """Every distinct Heat Pump System serving the Model's HB Rooms, in the order they first use them.

        Raises ValueError if two different ones share an identifier.
        """
        return self._distinct(HEAT_PUMP_SYSTEMS)

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]
        d = {}
        if abridged == False:
            d["type"] = "ModelPhHvacProperties"
        else:
            d["type"] = "ModelPhHvacPropertiesAbridged"
        # -- Each Ventilation, Hot Water, Heating and Heat Pump System and each Exhaust, Supportive and Renewable
        # -- Energy Device is written once, in full whatever 'abridged' is. Each HB Room has a
        # -- 'ventilation_system_id', a 'hot_water_system_id', and lists of 'heating_system_ids',
        # -- 'heat_pump_system_ids', 'exhaust_vent_device_ids', 'supportive_device_ids' and 'renewable_device_ids'.
        d["format_version"] = FORMAT_VERSION
        d["ventilation_systems"] = [sys.to_dict() for sys in self.ventilation_systems]
        d["hot_water_systems"] = [sys.to_dict() for sys in self.hot_water_systems]
        d["renewable_devices"] = [device.to_dict() for device in self.renewable_devices]
        d["supportive_devices"] = [device.to_dict() for device in self.supportive_devices]
        d["exhaust_vent_devices"] = [device.to_dict() for device in self.exhaust_vent_devices]
        d["heating_systems"] = [sys.to_dict() for sys in self.heating_systems]
        d["heat_pump_systems"] = [sys.to_dict() for sys in self.heat_pump_systems]
        return {"ph_hvac": d}

    @classmethod
    def from_dict(cls, _dict, host):
        # type: (dict[str, Any], Any) -> ModelPhHvacProperties
        if _dict["type"] not in _VALID_MODEL_HVAC_PROP_TYPES:
            raise ValueError(
                "Expected ModelPhHvacProperties or ModelPhHvacPropertiesAbridged. Got {}.".format(_dict["type"])
            )
        new_prop = cls(host)
        return new_prop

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
        """Return the shared systems of one category for each HB Room in a Model 'ph_hvac' dict, in HB Room order.

        A v2 file ('format_version': 2) defines each system once in the Model's list (such as
        'hot_water_systems') and links each HB Room by identifier (such as 'hot_water_system_id',
        null for none, or a list such as 'renewable_device_ids', [] for none). A v1 file embeds
        full systems on each HB Room. Either way each identifier becomes one read-only system
        shared by the HB Rooms that link to it.

        Arguments:
        ----------
            * category (_SharedSystemCategory): One of SHARED_SYSTEM_CATEGORIES, such as HOT_WATER_SYSTEMS.
            * hvac_dict (Dict[str, Any]): The Model's 'ph_hvac' properties dict.
            * room_hvac_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph_hvac'
                properties dict, or None.

        Returns:
        --------
            * List[Any]: Per HB Room, its system (None for none), or for a category with
                many per HB Room the list of them.
        """
        if read_format_version(hvac_dict) is None:
            if category.registry_key in hvac_dict:
                raise ValueError("This HB Model has Model {}s but no 'format_version'.".format(category.kind))
            rows = _v1_systems(category, room_hvac_dicts)
        else:
            rows = _v2_systems(category, hvac_dict, room_hvac_dicts)
        shared = {}  # type: Dict[str, Any]
        for row in rows:
            for sys in row:
                if sys.identifier not in shared:
                    shared[sys.identifier] = sys.as_read_only()
        rows = [[shared[sys.identifier] for sys in row] for row in rows]
        if category.many:
            return rows
        return [row[0] if row else None for row in rows]

    def apply_properties_from_dict(self, data):
        # type: (Dict[str, Any]) -> None
        """Apply the ".ph_hvac" properties of a dictionary to the host Model of this object.

        This method is called when the HB-Model is de-serialized from a dict back into
        a Python object. It expects ``data`` to match the host Model's geometry hierarchy,
        record types, object counts, and order across Rooms, Faces, Apertures, Doors,
        and Shades. Direct in-place calls also require unique identifiers per host kind
        across the Model; fresh ``Model.from_dict(data)`` loads continue to accept
        legacy files whose geometry repeats an identifier.

        All alignment checks and property validations run before any attribute on the
        host Model is changed, so rejected input leaves the live Model unchanged. When
        geometry, containment, duplicate identifiers, or object order in ``data`` differ
        from the host Model, load a fresh Model with ``Model.from_dict(data)`` instead
        of applying in place.

        Arguments:
        ----------
            * data (dict[str, Any]): A dictionary representation of an entire honeybee-core
                Model. Note that this dictionary must have ModelPhHvacProperties
                in order for this method to successfully apply the .ph_hvac properties.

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
        if self.host is None:
            raise ValueError("ModelPhHvacProperties has no host Model.")
        if not isinstance(data, dict) or data.get("type") != "Model":
            raise ValueError(
                "Expected a Honeybee Model dictionary. Got: {!r}.".format(
                    data.get("type") if isinstance(data, dict) else type(data).__name__
                )
            )
        model_props = data.get("properties")
        if (
            not isinstance(model_props, dict)
            or "ph_hvac" not in model_props
            or not isinstance(model_props["ph_hvac"], dict)
        ):
            raise ValueError("Dictionary possesses no ModelPhHvacProperties.")
        hvac_dict = model_props["ph_hvac"]
        if "type" in hvac_dict and hvac_dict["type"] not in _VALID_MODEL_HVAC_PROP_TYPES:
            raise ValueError("Expected one of {}. Got {!r}.".format(_VALID_MODEL_HVAC_PROP_TYPES, hvac_dict["type"]))

        # -- 1) Verify geometry alignment and collect (host, ph_hvac_dict) pairs in one pass.
        (
            room_pairs,
            face_pairs,
            aperture_pairs,
            door_pairs,
            shade_pairs,
        ) = _collect_aligned_extension_dicts(
            self.host,
            data,
            "ph_hvac",
            extension_label="PH-HVAC",
            allow_duplicate_ids=_is_fresh_model_load(self.host, data),
        )

        check_links_have_their_model_extension(
            data, "ph", ("ph_bldg_segment_id", "ph_foundation_ids", "thermal_bridge_collection_id")
        )

        # -- 2) Preflight-load all model-level and room-shared HVAC objects off the live host.
        _ = self.load_properties_from_dict(data)
        room_hvac_dicts = [room_dict for _, room_dict in room_pairs]
        hvac_dict = model_props["ph_hvac"]
        rm_systems = {}  # type: Dict[str, List[Any]] # -- Per category, what serves each HB Room
        mechanical_systems = {}  # type: Dict[str, Dict[str, Any]] # -- Per category, by identifier
        for category in SHARED_SYSTEM_CATEGORIES:
            key = category.registry_key
            rm_systems[key] = self.load_room_systems_from_dict(category, hvac_dict, room_hvac_dicts)
            if category.many:
                mechanical_systems[key] = dict((s.identifier, s) for systems in rm_systems[key] for s in systems)
            else:
                mechanical_systems[key] = _systems_by_room_key(category, room_hvac_dicts, rm_systems[key])

        # -- 3) Preflight-validate all sub-model property dicts off the live host.
        staged_rooms = []  # type: List[Optional[RoomPhHvacProperties]]
        for (room, room_dict), vent_system, hw_system in zip(
            room_pairs,
            rm_systems[VENTILATION_SYSTEMS.registry_key],
            rm_systems[HOT_WATER_SYSTEMS.registry_key],
        ):
            if room_dict is None:
                staged_rooms.append(None)
                continue
            staged_room = RoomPhHvacProperties(room)
            # -- A v1 HB Room's own embedded copy may differ from the system it now shares, so
            # -- the shared systems are set after the per-HB Room lookup.
            staged_room.apply_properties_from_dict(room_dict, mechanical_systems)
            staged_room.set_ventilation_system(vent_system)  # -- Read-only, shared
            staged_room.set_hot_water_system(hw_system)  # -- Read-only, shared
            staged_rooms.append(staged_room)

        staged_faces = []  # type: List[Tuple[Any, Dict[str, Any]]]
        for face, face_dict in face_pairs:
            if face_dict is None:
                continue
            FacePhHvacProperties(face).apply_properties_from_dict(face_dict)
            staged_faces.append((face, face_dict))

        staged_apertures = []  # type: List[Tuple[Any, Dict[str, Any]]]
        for aperture, ap_dict in aperture_pairs:
            if ap_dict is None:
                continue
            AperturePhHvacProperties(aperture).apply_properties_from_dict(ap_dict)
            staged_apertures.append((aperture, ap_dict))

        staged_doors = []  # type: List[Tuple[Any, Dict[str, Any]]]
        for door, dr_dict in door_pairs:
            if dr_dict is None:
                continue
            DoorPhHvacProperties(door).apply_properties_from_dict(dr_dict)
            staged_doors.append((door, dr_dict))

        staged_shades = []  # type: List[Tuple[Any, Dict[str, Any]]]
        for shade, shd_dict in shade_pairs:
            if shd_dict is None:
                continue
            ShadePhHvacProperties(shade).apply_properties_from_dict(shd_dict)
            staged_shades.append((shade, shd_dict))

        # -- 4) Commit all validated updates in place (cannot fail from invalid input).
        for (room, _), staged_room in zip(room_pairs, staged_rooms):
            if staged_room is None:
                existing_room_hvac = getattr(room.properties, "_ph_hvac", None)
                if existing_room_hvac is not None:
                    existing_room_hvac.clear_systems()
                    existing_room_hvac.id_num = 0
            else:
                room.properties.ph_hvac._copy_applied_properties_from(staged_room)

        for face, face_dict in staged_faces:
            face.properties.ph_hvac.apply_properties_from_dict(face_dict)

        for aperture, ap_dict in staged_apertures:
            aperture.properties.ph_hvac.apply_properties_from_dict(ap_dict)

        for door, dr_dict in staged_doors:
            door.properties.ph_hvac.apply_properties_from_dict(dr_dict)

        for shade, shd_dict in staged_shades:
            shade.properties.ph_hvac.apply_properties_from_dict(shd_dict)


def _systems_by_room_key(category, room_hvac_dicts, rm_systems):
    # type: (_SharedSystemCategory, List[Optional[Dict[str, Any]]], List[Optional[Any]]) -> Dict[str, Any]
    """Map the identifier each HB Room dict names (its link, or its v1 embedded copy's) to its loaded system.

    A merged v1 copy (see merge_v1_hot_water_copies) is reached by the identifier its HB Room still names.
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
    # type: (_SharedSystemCategory, List[Optional[Dict[str, Any]]]) -> List[List[Any]]
    """Read the full systems each v1 HB Room embeds. Copies of one identifier must agree, once loaded."""
    rows = []  # type: List[List[Any]]
    sources = []
    for i, rm_dict in enumerate(room_hvac_dicts):
        rm_dict = rm_dict or {}
        if category.link_key in rm_dict:
            raise ValueError("This HB Model has HB Room {} links but no 'format_version'.".format(category.kind))
        embedded = rm_dict.get(category.inline_key)
        if category.many:
            embedded = embedded or []
            if not isinstance(embedded, list):
                raise ValueError("An HB Room's '{}' must be a list. Got: {!r}.".format(category.inline_key, embedded))
        else:
            embedded = [embedded] if embedded else []
        # -- Compare loaded systems, so copies that differ only in omitted legacy defaults agree.
        row = []  # type: List[Any]
        for sys_dict in embedded:
            system = category.from_dict(sys_dict)
            sources.append(("HB Room {} in the file".format(i), system))
            if all(system.identifier != other.identifier for other in row):  # -- v1 kept one per identifier
                row.append(system)
        rows.append(row)
    category.distinct(sources)  # -- Refuses different copies under one identifier
    if category.merge_v1_copies is not None:
        merged = category.merge_v1_copies([row[0] if row else None for row in rows])
        rows = [[sys] if sys is not None else [] for sys in merged]
    return rows


def _v2_room_keys(category, rm_dict):
    # type: (_SharedSystemCategory, Dict[str, Any]) -> List[str]
    """Return the identifiers one v2 HB Room dict links to in a category (none, one, or a list)."""
    kind = category.kind
    if category.inline_key in rm_dict:
        raise ValueError("An HB Room in an HB Model must link to its {} by '{}'.".format(kind, category.link_key))
    if category.link_key not in rm_dict:
        none = "[]" if category.many else "null"
        raise ValueError("An HB Room has no '{}' (use {} for no {}).".format(category.link_key, none, kind))
    link = rm_dict[category.link_key]
    if category.many:
        if not isinstance(link, list):
            raise ValueError(
                "An HB Room's '{}' must be a list of {} identifiers. Got: {!r}.".format(category.link_key, kind, link)
            )
        keys = link
    else:
        keys = [] if link is None else [link]
    for key in keys:
        if not isinstance(key, _TEXT):
            what = "a list of {} identifiers".format(kind) if category.many else "a {} identifier or null".format(kind)
            raise ValueError("An HB Room's '{}' must be {}. Got: {!r}.".format(category.link_key, what, link))
    if len(set(keys)) != len(keys):
        raise ValueError("An HB Room's '{}' lists the same {} twice: {!r}.".format(category.link_key, kind, link))
    return keys


def _v2_systems(category, hvac_dict, room_hvac_dicts):
    # type: (_SharedSystemCategory, Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[List[Any]]
    """Resolve each HB Room's links against the Model's definitions of one category."""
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
        definitions[raw_id] = category.from_dict(sys_dict)
    category.distinct(("the HB Model", s) for s in definitions.values())  # -- Checks each one's children

    rows = []  # type: List[List[Any]]
    used = set()
    for rm_dict in room_hvac_dicts:
        if rm_dict is None:  # -- An HB Room without PH-HVAC properties
            rows.append([])
            continue
        if not isinstance(rm_dict, dict):
            raise ValueError("An HB Room's 'ph_hvac' properties must be a dict. Got: {!r}.".format(rm_dict))
        row = []
        for key in _v2_room_keys(category, rm_dict):
            if key not in definitions:
                raise ValueError(
                    "An HB Room links to {} {!r}, which this HB Model does not define. The program that wrote "
                    "the file lost it: export the HB Model again.".format(kind, key)
                )
            used.add(key)
            row.append(definitions[key])
        rows.append(row)
    unused = sorted(set(definitions) - used)
    if unused:
        raise ValueError("No HB Room uses {}s: {}.".format(kind, ", ".join(unused)))
    return rows
