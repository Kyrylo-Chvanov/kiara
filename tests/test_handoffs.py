from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.adk.tools import FunctionTool

from kiara.escalation import tools
from kiara.escalation.queue import HandoffQueue, HandoffStatus
from kiara.operator_api import router


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "kiara.db"
    monkeypatch.setenv("KIARA_DB_PATH", str(path))
    tools.queue.cache_clear()
    yield path
    tools.queue.cache_clear()


@pytest.fixture
def client(db_path):
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def context(session_id: str) -> SimpleNamespace:
    return SimpleNamespace(session=SimpleNamespace(id=session_id), user_id="widget")


def test_add_returns_numbered_handoffs(db_path):
    queue = HandoffQueue()

    first = queue.add(session_id="s1", user_id="widget", reason="Wants a person")
    second = queue.add(session_id="s2", user_id="widget", reason="Card problem")

    assert (first.number, second.number) == ("HO-000001", "HO-000002")
    assert first.status == HandoffStatus.QUEUED


def test_same_session_is_queued_only_once(db_path):
    queue = HandoffQueue()

    first = queue.add(session_id="s1", user_id="widget", reason="Wants a person")
    again = queue.add(session_id="s1", user_id="widget", reason="Asks again")

    assert again == first
    assert len(queue.list()) == 1


def test_attend_moves_the_handoff_to_the_end(db_path):
    queue = HandoffQueue()
    queue.add(session_id="s1", user_id="widget", reason="First")
    queue.add(session_id="s2", user_id="widget", reason="Second")

    attended = queue.attend("HO-000001")

    assert attended.status == HandoffStatus.ATTENDED
    assert attended.attended_at is not None
    assert [handoff.number for handoff in queue.list()] == ["HO-000002", "HO-000001"]


def test_session_can_be_queued_again_after_being_attended(db_path):
    queue = HandoffQueue()
    queue.add(session_id="s1", user_id="widget", reason="First time")
    queue.attend("HO-000001")

    again = queue.add(session_id="s1", user_id="widget", reason="Second time")

    assert again.number == "HO-000002"


@pytest.mark.parametrize("number", ["HO-000099", "HO-abc", "INC-000001", ""])
def test_attend_returns_none_for_unknown_numbers(db_path, number):
    assert HandoffQueue().attend(number) is None


def test_request_handoff_uses_the_session_from_the_tool_context(db_path):
    result = tools.request_handoff("Wants to talk to a person", context("session-42"))

    assert result["status"] == "queued"
    assert result["handoff"]["session_id"] == "session-42"
    assert result["handoff"]["user_id"] == "widget"


def test_tool_context_is_not_part_of_the_schema():
    schema = FunctionTool(tools.request_handoff)._get_declaration().parameters_json_schema

    assert list(schema["properties"]) == ["reason"]


def test_operator_endpoints(client):
    tools.request_handoff("Wants to talk to a person", context("s1"))

    listed = client.get("/handoffs").json()
    attended = client.post("/handoffs/HO-000001/attend")
    missing = client.post("/handoffs/HO-000099/attend")

    assert [handoff["number"] for handoff in listed] == ["HO-000001"]
    assert attended.status_code == 200
    assert attended.json()["status"] == "attended"
    assert missing.status_code == 404
