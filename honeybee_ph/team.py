# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Project Team-Member Classes."""

from copy import copy

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # Python 2.7

from honeybee_ph import _base


class ProjectTeamMember(_base._Base):
    """A single member of the project team (client, owner, designer, etc.).

    Attributes:
        name (Optional[str]): Full name of the team member.
        street (Optional[str]): Street address.
        city (Optional[str]): City name.
        post_code (Optional[str]): Postal or ZIP code.
        telephone (Optional[str]): Phone number.
        email (Optional[str]): Email address.
        license_number (Optional[str]): Professional license number.
    """

    def __init__(
        self,
        _name=None,
        _street=None,
        _city=None,
        _post_code=None,
        _telephone=None,
        _email=None,
        _license_number=None,
    ):
        # type: (Optional[str], Optional[str], Optional[str], Optional[str], Optional[str], Optional[str], Optional[str]) -> None
        super(ProjectTeamMember, self).__init__()
        self.name = _name
        self.street = _street
        self.city = _city
        self.post_code = _post_code
        self.telephone = _telephone
        self.email = _email
        self.license_number = _license_number

    def duplicate(self):
        # type: () -> ProjectTeamMember
        new_obj = ProjectTeamMember(
            self.name,
            self.street,
            self.city,
            self.post_code,
            self.telephone,
            self.email,
            self.license_number,
        )
        new_obj.set_base_attrs_from_source(self)
        return new_obj

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}
        d["name"] = self.name
        d["street"] = self.street
        d["city"] = self.city
        d["post_code"] = self.post_code
        d["telephone"] = self.telephone
        d["email"] = self.email
        d["license_number"] = self.license_number
        d["identifier"] = self.identifier
        d["user_data"] = self.user_data
        d["display_name"] = self.display_name
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> ProjectTeamMember
        new_obj = cls(
            _input_dict["name"],
            _input_dict["street"],
            _input_dict["city"],
            _input_dict["post_code"],
            _input_dict["telephone"],
            _input_dict["email"],
            _input_dict["license_number"],
        )
        identifier = _input_dict.get("identifier")
        if identifier is not None:
            new_obj.identifier = identifier
        new_obj.user_data = copy(_input_dict.get("user_data") or {})
        display_name = _input_dict.get("display_name")
        new_obj.display_name = display_name if display_name is not None else new_obj.identifier
        return new_obj

    def __str__(self):
        return "{}(name={}, street={})".format(self.__class__.__name__, self.name, self.street)

    def __repr__(self):
        return str(self)

    def ToString(self):
        return str(self)


class ProjectTeam(_base._Base):
    """The collection of team members associated with a Passive House project.

    Holds references to the customer, building contact, owner, and designer.
    Each role is represented by a ProjectTeamMember instance. It also holds the
    project data that goes with them: the project's name, the year of construction
    and whether the owner is the client.

    Attributes:
        project_name (Optional[str]): The project's name, as METr shows it. Default: None.
        customer (ProjectTeamMember): The customer or client contact.
        building (ProjectTeamMember): The building contact.
        owner (ProjectTeamMember): The building owner.
        designer (ProjectTeamMember): The project designer or architect.
        project_date (str): The project date string. Not written to HBJSON. Default: "".
        owner_is_client (bool): True if the owner is also the client. Default: False.
        year_constructed (int): Year the building was constructed; 0 when not known. Default: 0.
        image (Optional[Any]): Project image data. Not written to HBJSON. Default: None.
    """

    def __init__(self):
        # type: () -> None
        super(ProjectTeam, self).__init__()
        self.project_name = None  # type: Optional[str]
        self.customer = ProjectTeamMember()
        self.building = ProjectTeamMember()
        self.owner = ProjectTeamMember()
        self.designer = ProjectTeamMember()
        self.project_date = ""
        self.owner_is_client = False
        self.year_constructed = 0
        self.image = None

    def duplicate(self):
        # type: () -> ProjectTeam
        new_obj = ProjectTeam()
        new_obj.set_base_attrs_from_source(self)
        new_obj.customer = self.customer.duplicate()
        new_obj.building = self.building.duplicate()
        new_obj.owner = self.owner.duplicate()
        new_obj.designer = self.designer.duplicate()
        new_obj.project_name = self.project_name
        new_obj.owner_is_client = self.owner_is_client
        new_obj.year_constructed = self.year_constructed
        return new_obj

    def to_dict(self):
        # type: () -> Dict[str, Any]
        d = {}
        d["identifier"] = self.identifier
        d["user_data"] = self.user_data
        d["display_name"] = self.display_name
        d["project_name"] = self.project_name
        d["customer"] = self.customer.to_dict()
        d["building"] = self.building.to_dict()
        d["owner"] = self.owner.to_dict()
        d["designer"] = self.designer.to_dict()
        d["owner_is_client"] = self.owner_is_client
        d["year_constructed"] = self.year_constructed
        return d

    @classmethod
    def from_dict(cls, _input_dict):
        # type: (Dict[str, Any]) -> ProjectTeam
        new_obj = cls()
        identifier = _input_dict.get("identifier")
        if identifier is not None:
            new_obj.identifier = identifier
        new_obj.user_data = copy(_input_dict.get("user_data") or {})
        display_name = _input_dict.get("display_name")
        new_obj.display_name = display_name if display_name is not None else new_obj.identifier
        new_obj.customer = ProjectTeamMember.from_dict(_input_dict.get("customer", ProjectTeamMember().to_dict()))
        new_obj.building = ProjectTeamMember.from_dict(_input_dict.get("building", ProjectTeamMember().to_dict()))
        new_obj.owner = ProjectTeamMember.from_dict(_input_dict.get("owner", ProjectTeamMember().to_dict()))
        new_obj.designer = ProjectTeamMember.from_dict(_input_dict.get("designer", ProjectTeamMember().to_dict()))
        new_obj.project_name = _input_dict.get("project_name", None)
        new_obj.owner_is_client = _input_dict.get("owner_is_client", False)
        new_obj.year_constructed = _input_dict.get("year_constructed", 0)
        return new_obj
