# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""HB-PH-HVAC Model Properties."""

try:
    from typing import Any, Dict, List, Optional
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
    from honeybee_phhvac.hot_water_system import PhHotWaterSystem
    from honeybee_phhvac.renewable_devices import PhRenewableEnergyDeviceBuilder
    from honeybee_phhvac.supportive_device import PhSupportiveDevice
    from honeybee_phhvac.ventilation import PhExhaustDeviceBuilder, PhVentilationSystem, distinct_ventilation_systems
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_phhvac:\n\t{}".format(e))

try:
    from honeybee_ph.properties.model import check_links_have_their_model_extension
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph:\n\t{}".format(e))


# -- The Model 'ph_hvac' layout. 2 stores each Ventilation System once at the Model level and
# -- links each HB Room to it by identifier. The other HVAC categories are still written on each
# -- HB Room until their own phases. Files without the key are v1.
REGISTRY_VERSION = 2

try:
    _TEXT = basestring  # type: ignore
except NameError:
    _TEXT = str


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

    def to_dict(self, abridged=False):
        # type: (bool) -> dict[str, dict]
        d = {}
        if abridged == False:
            d["type"] = "ModelPhHvacProperties"
        else:
            d["type"] = "ModelPhHvacPropertiesAbridged"
        # -- Each Ventilation System is written once. Each HB Room has a 'ventilation_system_id'.
        d["registry_version"] = REGISTRY_VERSION
        d["ventilation_systems"] = [sys.to_dict() for sys in self.ventilation_systems]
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

        v1 HB Rooms embed every system. In a v2 file the Ventilation Systems are
        read from the Model instead (see load_room_ventilation_systems_from_dict).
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

        embedded = [(d or {}).get("ventilation_system") for d in data]
        systems = [PhVentilationSystem.from_dict(d) for d in embedded if d]
        sources = [("HB Room {} in the file".format(i), sys) for i, sys in enumerate(systems)]
        # -- Copies of one identifier must agree once loaded. The exporter's 'id_num' is ignored.
        for sys in distinct_ventilation_systems(sources):
            mechanical_systems["ventilation_systems"][sys.identifier] = sys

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

            d = room_dict.get("hot_water_system", {})
            if d:
                mechanical_systems["hot_water_systems"][d["identifier"]] = PhHotWaterSystem.from_dict(d)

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
    def load_room_ventilation_systems_from_dict(hvac_dict, room_hvac_dicts):
        # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Optional[PhVentilationSystem]]
        """Return the Ventilation System of each HB Room in a Model 'ph_hvac' dict, in HB Room order.

        A v2 file ('registry_version': 2) defines each system once in the Model's
        'ventilation_systems' and links each HB Room by 'ventilation_system_id' (null for
        none). A v1 file embeds a full system on each HB Room. Either way each identifier
        becomes one read-only system shared by the HB Rooms that link to it.

        Arguments:
        ----------
            * hvac_dict (Dict[str, Any]): The Model's 'ph_hvac' properties dict.
            * room_hvac_dicts (List[Optional[Dict[str, Any]]]): Each HB Room's 'ph_hvac'
                properties dict, or None.

        Returns:
        --------
            * List[Optional[PhVentilationSystem]]: One per HB Room, None for no system.
        """
        if _registry_version(hvac_dict) is None:
            if "ventilation_systems" in hvac_dict:
                raise ValueError("This HB Model has Model Ventilation Systems but no 'registry_version'.")
            systems = _v1_ventilation_systems(room_hvac_dicts)
        else:
            systems = _v2_ventilation_systems(hvac_dict, room_hvac_dicts)
        shared = {}  # type: Dict[str, PhVentilationSystem]
        for sys in systems:
            if sys is not None and sys.identifier not in shared:
                shared[sys.identifier] = sys.as_read_only()
        return [shared[sys.identifier] if sys is not None else None for sys in systems]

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
        mechanical_systems = self._build_mechanical_devices_from_dict(room_ph_dicts)
        mechanical_systems["ventilation_systems"] = dict((s.identifier, s) for s in rm_ventilation_systems if s)

        # -------------------------------------------------------------------------------
        # -- Pass the Mechanical Devices to the Rooms
        for room, room_dict, vent_system in zip(self.host.rooms, room_ph_dicts, rm_ventilation_systems):
            if not room_dict:
                continue
            room.properties.ph_hvac.apply_properties_from_dict(room_dict, mechanical_systems)
            room.properties.ph_hvac.set_ventilation_system(vent_system)  # -- Read-only, shared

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


def _v1_ventilation_systems(room_hvac_dicts):
    # type: (List[Optional[Dict[str, Any]]]) -> List[Optional[PhVentilationSystem]]
    """Read the full system each v1 HB Room embeds. Copies of one identifier must agree, once loaded."""
    systems = []  # type: List[Optional[PhVentilationSystem]]
    sources = []
    for i, rm_dict in enumerate(room_hvac_dicts):
        rm_dict = rm_dict or {}
        if "ventilation_system_id" in rm_dict:
            raise ValueError("This HB Model has HB Room Ventilation System links but no 'registry_version'.")
        sys_dict = rm_dict.get("ventilation_system")
        # -- Compare loaded systems, so copies that differ only in omitted legacy defaults agree.
        system = PhVentilationSystem.from_dict(sys_dict) if sys_dict else None
        systems.append(system)
        sources.append(("HB Room {} in the file".format(i), system))
    distinct_ventilation_systems(sources)  # -- Refuses different copies under one identifier
    return systems


def _v2_ventilation_systems(hvac_dict, room_hvac_dicts):
    # type: (Dict[str, Any], List[Optional[Dict[str, Any]]]) -> List[Optional[PhVentilationSystem]]
    """Resolve each HB Room's 'ventilation_system_id' against the Model's 'ventilation_systems'."""
    definition_dicts = hvac_dict.get("ventilation_systems", [])
    if not isinstance(definition_dicts, list):
        raise ValueError("The HB Model's 'ventilation_systems' must be a list. Got: {!r}.".format(definition_dicts))
    definitions = {}  # type: Dict[str, PhVentilationSystem]
    for sys_dict in definition_dicts:
        raw_id = sys_dict.get("identifier") if isinstance(sys_dict, dict) else None
        if not raw_id or not isinstance(raw_id, _TEXT):
            raise ValueError(
                "The HB Model defines a Ventilation System whose identifier is not text: {!r}.".format(raw_id)
            )
        if raw_id in definitions:
            raise ValueError("The HB Model defines Ventilation System {!r} twice.".format(raw_id))
        definitions[raw_id] = PhVentilationSystem.from_dict(sys_dict)
    distinct_ventilation_systems(("the HB Model", s) for s in definitions.values())  # -- Checks each one's ducts

    systems = []  # type: List[Optional[PhVentilationSystem]]
    used = set()
    for rm_dict in room_hvac_dicts:
        if rm_dict is None:  # -- An HB Room without PH-HVAC properties
            systems.append(None)
            continue
        if not isinstance(rm_dict, dict):
            raise ValueError("An HB Room's 'ph_hvac' properties must be a dict. Got: {!r}.".format(rm_dict))
        if "ventilation_system" in rm_dict:
            raise ValueError(
                "An HB Room in an HB Model must link to its Ventilation System by 'ventilation_system_id'."
            )
        if "ventilation_system_id" not in rm_dict:
            raise ValueError("An HB Room has no 'ventilation_system_id' (use null for no Ventilation System).")
        key = rm_dict["ventilation_system_id"]
        if key is None:
            systems.append(None)
            continue
        if not isinstance(key, _TEXT):
            raise ValueError(
                "An HB Room's 'ventilation_system_id' must be a Ventilation System identifier or null. "
                "Got: {!r}.".format(key)
            )
        if key not in definitions:
            raise ValueError(
                "An HB Room links to Ventilation System {!r}, which this HB Model does not define. The "
                "program that wrote the file lost it: export the HB Model again.".format(key)
            )
        used.add(key)
        systems.append(definitions[key])
    unused = sorted(set(definitions) - used)
    if unused:
        raise ValueError("No HB Room uses Ventilation Systems: {}.".format(", ".join(unused)))
    return systems
