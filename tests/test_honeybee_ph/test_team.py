from honeybee_ph.team import ProjectTeam, ProjectTeamMember


def test_ProjectTeamMember():
    team_member = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    assert team_member.name == "John Doe"
    assert team_member.street == "123 Main St."
    assert team_member.city == "Anytown"
    assert team_member.post_code == "12345"
    assert team_member.telephone == "555-555-5555"
    assert team_member.email == None
    assert team_member.license_number == None


def test_ProjectTeam_customer():
    team = ProjectTeam()
    team.customer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    assert team.customer.name == "John Doe"
    assert team.customer.street == "123 Main St."
    assert team.customer.city == "Anytown"
    assert team.customer.post_code == "12345"
    assert team.customer.telephone == "555-555-5555"
    assert team.customer.email == None
    assert team.customer.license_number == None


def test_ProjectTeam_owner():
    team = ProjectTeam()
    team.owner = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    assert team.owner.name == "John Doe"
    assert team.owner.street == "123 Main St."
    assert team.owner.city == "Anytown"
    assert team.owner.post_code == "12345"
    assert team.owner.telephone == "555-555-5555"
    assert team.owner.email == None
    assert team.owner.license_number == None


def test_ProjectTeam_building():
    team = ProjectTeam()
    team.building = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    assert team.building.name == "John Doe"
    assert team.building.street == "123 Main St."
    assert team.building.city == "Anytown"
    assert team.building.post_code == "12345"
    assert team.building.telephone == "555-555-5555"
    assert team.building.email == None
    assert team.building.license_number == None


def test_ProjectTeam_designer():
    team = ProjectTeam()
    team.designer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    assert team.designer.name == "John Doe"
    assert team.designer.street == "123 Main St."
    assert team.designer.city == "Anytown"
    assert team.designer.post_code == "12345"
    assert team.designer.telephone == "555-555-5555"
    assert team.designer.email == None
    assert team.designer.license_number == None


def test_ProjectTeam_duplicate():
    team = ProjectTeam()
    team.customer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.owner = ProjectTeamMember("Jane Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.building = ProjectTeamMember("Joe Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.designer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team_dup = team.duplicate()
    assert team_dup.customer.name == "John Doe"
    assert team_dup.customer.street == "123 Main St."
    assert team_dup.customer.city == "Anytown"
    assert team_dup.customer.post_code == "12345"
    assert team_dup.customer.telephone == "555-555-5555"
    assert team_dup.customer.email == None
    assert team_dup.customer.license_number == None
    assert team_dup.owner.name == "Jane Doe"
    assert team_dup.owner.street == "123 Main St."
    assert team_dup.owner.city == "Anytown"
    assert team_dup.owner.post_code == "12345"
    assert team_dup.owner.telephone == "555-555-5555"
    assert team_dup.owner.email == None
    assert team_dup.owner.license_number == None
    assert team_dup.building.name == "Joe Doe"
    assert team_dup.building.street == "123 Main St."
    assert team_dup.building.city == "Anytown"
    assert team_dup.building.post_code == "12345"
    assert team_dup.building.telephone == "555-555-5555"
    assert team_dup.building.email == None
    assert team_dup.building.license_number == None
    assert team.designer.name == "John Doe"
    assert team.designer.street == "123 Main St."
    assert team.designer.city == "Anytown"
    assert team.designer.post_code == "12345"
    assert team.designer.telephone == "555-555-5555"
    assert team.designer.email == None
    assert team.designer.license_number == None


def test_ProjectTeam_to_from_dict_roundtrip():
    team = ProjectTeam()
    team.customer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.owner = ProjectTeamMember("Jane Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.building = ProjectTeamMember("Joe Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.designer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)

    team_dict = team.to_dict()
    team_dup = ProjectTeam.from_dict(team_dict)
    assert team_dup.to_dict() == team_dict

    team.user_data = {"test": "test"}
    team_dict = team.to_dict()
    team_dup = ProjectTeam.from_dict(team_dict)
    assert team_dup.to_dict() == team_dict
    assert "test" in team_dup.user_data


def test_ProjectTeamMember_to_from_dict_roundtrip():
    team = ProjectTeam()
    team.customer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.owner = ProjectTeamMember("Jane Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.building = ProjectTeamMember("Joe Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)
    team.designer = ProjectTeamMember("John Doe", "123 Main St.", "Anytown", "12345", "555-555-5555", None)

    team_dict = team.to_dict()
    team_dup = ProjectTeam.from_dict(team_dict)
    assert team_dup.to_dict() == team_dict

    team.user_data = {"test": "test"}
    team_dict = team.to_dict()
    team_dup = ProjectTeam.from_dict(team_dict)
    assert team_dup.to_dict() == team_dict
    assert "test" in team_dup.user_data


def test_ProjectTeam_from_dict_without_members():
    team = ProjectTeam.from_dict({})
    assert team.to_dict() == ProjectTeam.from_dict(team.to_dict()).to_dict()
    assert team.customer.name is None


def _team_with_project_data():
    team = ProjectTeam()
    team.project_name = "Example Project"
    team.year_constructed = 1931
    team.owner_is_client = True
    return team


def test_ProjectTeam_project_data_to_from_dict_roundtrip():
    team = ProjectTeam.from_dict(_team_with_project_data().to_dict())
    assert team.project_name == "Example Project"
    assert team.year_constructed == 1931
    assert team.owner_is_client is True


def test_ProjectTeam_project_data_duplicate():
    team = _team_with_project_data().duplicate()
    assert team.project_name == "Example Project"
    assert team.year_constructed == 1931
    assert team.owner_is_client is True


def test_ProjectTeam_from_legacy_dict_without_project_data():
    legacy = ProjectTeam().to_dict()
    for key in ("project_name", "year_constructed", "owner_is_client"):
        del legacy[key]
    team = ProjectTeam.from_dict(legacy)
    assert team.project_name is None
    assert team.year_constructed == 0
    assert team.owner_is_client is False


def test_ProjectTeam_from_dict_missing_or_none_identifier_keeps_generated_uuid():
    for raw in ({}, {"identifier": None, "display_name": None}):
        team = ProjectTeam.from_dict(raw)
        assert team.identifier
        assert team.identifier != "None"
        assert team.display_name == team.identifier
        assert team.customer.identifier
        assert team.customer.identifier != "None"

    explicit = ProjectTeam().to_dict()
    explicit["identifier"] = "team-id"
    del explicit["display_name"]
    restored = ProjectTeam.from_dict(explicit)
    assert restored.identifier == "team-id"
    assert restored.display_name == "team-id"

    explicit["display_name"] = ""
    assert ProjectTeam.from_dict(explicit).display_name == ""


def test_ProjectTeamMember_from_dict_missing_or_none_identifier_keeps_generated_uuid():
    for patch in ({}, {"identifier": None, "display_name": None}):
        d = ProjectTeamMember("Jane").to_dict()
        del d["identifier"]
        del d["display_name"]
        d.update(patch)
        member = ProjectTeamMember.from_dict(d)
        assert member.identifier
        assert member.identifier != "None"
        assert member.display_name == member.identifier

    explicit = ProjectTeamMember("Jane").to_dict()
    explicit["identifier"] = "member-id"
    explicit["display_name"] = ""
    explicit["user_data"] = {"k": "v"}
    restored = ProjectTeamMember.from_dict(explicit)
    explicit["user_data"]["k"] = "mutated"
    assert restored.identifier == "member-id"
    assert restored.display_name == ""
    assert restored.user_data == {"k": "v"}
    explicit["user_data"] = None
    assert ProjectTeamMember.from_dict(explicit).user_data == {}

    team_dict = ProjectTeam().to_dict()
    team_dict["user_data"] = {"k": "v"}
    restored_team = ProjectTeam.from_dict(team_dict)
    team_dict["user_data"]["k"] = "mutated"
    assert restored_team.user_data == {"k": "v"}
    team_dict["user_data"] = None
    assert ProjectTeam.from_dict(team_dict).user_data == {}
