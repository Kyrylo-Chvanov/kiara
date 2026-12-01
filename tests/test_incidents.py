import pytest
from google.adk.tools import FunctionTool
from pydantic import ValidationError

from kiara.incident import tools
from kiara.incident.storage import Category, Incident, IncidentStore, NewIncident, Status


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "incidents.db"
    monkeypatch.setenv("KIARA_DB_PATH", str(path))
    tools.store.cache_clear()
    yield path
    tools.store.cache_clear()


def test_numbers_are_consecutive(db_path):
    store = IncidentStore()

    first = store.create(NewIncident(category=Category.LOST_OR_STOLEN_CARD, description="Card stolen"))
    second = store.create(NewIncident(category=Category.CARD_PROBLEM, description="Card declined"))

    assert (first.number, second.number) == ("INC-000001", "INC-000002")
    assert first.status == Status.OPEN


def test_get_returns_the_saved_incident(db_path):
    store = IncidentStore()
    created = store.create(NewIncident(category=Category.TRANSFER_PROBLEM, description="Transfer never arrived"))

    assert store.get("INC-000001") == created
    assert store.get(" inc-000001 ") == created


@pytest.mark.parametrize("number", ["INC-000999", "INC-1", "hello", ""])
def test_get_returns_none_for_unknown_numbers(db_path, number):
    assert IncidentStore().get(number) is None


@pytest.mark.parametrize(
    ("category", "description"),
    [("pizza", "Valid description"), ("other", "My house is on fire"), ("card_problem", "abc"), ("card_problem", "x" * 501)],
)
def test_new_incident_rejects_invalid_data(category, description):
    with pytest.raises(ValidationError):
        NewIncident(category=category, description=description)


def test_create_incident_returns_valid_json(db_path):
    result = tools.create_incident("unrecognized_charge", "Unknown charge of 49.99 euros")

    assert result["status"] == "created"
    incident = Incident.model_validate(result["incident"])
    assert incident.number == "INC-000001"
    assert incident.category == Category.UNRECOGNIZED_CHARGE


def test_create_incident_reports_invalid_data(db_path):
    result = tools.create_incident("pizza", "abc")

    assert result["status"] == "error"
    assert "category" in result["message"]
    assert "description" in result["message"]
    assert IncidentStore().get("INC-000001") is None


def test_get_incident_status(db_path):
    tools.create_incident("access_problem", "Can't log in to the app")

    found = tools.get_incident_status("INC-000001")
    missing = tools.get_incident_status("INC-000002")

    assert found["status"] == "found"
    assert found["incident"]["status"] == "open"
    assert missing["status"] == "not_found"


def test_tool_schema_only_allows_known_categories():
    schema = FunctionTool(tools.create_incident)._get_declaration().parameters_json_schema

    assert schema["$defs"]["Category"]["enum"] == [category.value for category in Category]
