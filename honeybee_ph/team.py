# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Project Team-Member Classes."""

try:
    from typing import Any, Dict, Optional
except ImportError:
    pass  # Python 2.7

from honeybee_ph import _base

try:
    from honeybee_ph_utils.validation import require_bool, require_dict, require_int, require_text
except ImportError as e:
    raise ImportError("\nFailed to import honeybee_ph_utils:\n\t{}".format(e))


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
        require_dict(_input_dict, "ProjectTeamMember")
        if "identifier" in _input_dict:
            require_text(_input_dict["identifier"], "identifier", allow_none=True)
        if "display_name" in _input_dict:
            require_text(_input_dict["display_name"], "display_name", allow_none=True)

        new_obj = cls(
            require_text(_input_dict.get("name", None), "name", allow_none=True),
            require_text(_input_dict.get("street", None), "street", allow_none=True),
            require_text(_input_dict.get("city", None), "city", allow_none=True),
            require_text(_input_dict.get("post_code", None), "post_code", allow_none=True),
            require_text(_input_dict.get("telephone", None), "telephone", allow_none=True),
            require_text(_input_dict.get("email", None), "email", allow_none=True),
            require_text(_input_dict.get("license_number", None), "license_number", allow_none=True),
        )
        new_obj.set_base_attrs_from_dict(_input_dict)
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
        require_dict(_input_dict, "ProjectTeam")
        if "identifier" in _input_dict:
            require_text(_input_dict["identifier"], "identifier", allow_none=True)
        if "display_name" in _input_dict:
            require_text(_input_dict["display_name"], "display_name", allow_none=True)

        new_obj = cls()
        new_obj.set_base_attrs_from_dict(_input_dict)
        for role in ("customer", "building", "owner", "designer"):
            if role in _input_dict:
                role_dict = require_dict(_input_dict[role], "ProjectTeam.{}".format(role))
                setattr(new_obj, role, ProjectTeamMember.from_dict(role_dict))

        new_obj.project_name = (
            require_text(_input_dict["project_name"], "project_name", allow_none=True)
            if "project_name" in _input_dict
            else None
        )
        new_obj.owner_is_client = (
            require_bool(_input_dict["owner_is_client"], "owner_is_client")
            if "owner_is_client" in _input_dict
            else False
        )
        year_constructed = (
            require_int(_input_dict["year_constructed"], "year_constructed") if "year_constructed" in _input_dict else 0
        )
        if year_constructed < 0:
            raise ValueError("Expected non-negative int for 'year_constructed'. Got: {!r}.".format(year_constructed))
        new_obj.year_constructed = year_constructed
        return new_obj
