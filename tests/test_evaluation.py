from evaluation.evaluate import (
    allowed_numbers,
    build_report,
    check_faq,
    check_handoff,
    check_incident,
    check_out_of_scope,
    missing_facts,
    normalize,
    summarize,
)

INCIDENT = {
    "category": "lost_or_stolen_card",
    "description": "Card stolen on the train",
    "number": "INC-000007",
    "status": "open",
    "created_at": "2026-12-05T12:00:00Z",
}


def text_event(author, text, partial=False):
    return {"author": author, "partial": partial, "content": {"parts": [{"text": text}]}, "modelVersion": "gemini-x"}


def call_event(author, name, args):
    return {"author": author, "content": {"parts": [{"functionCall": {"name": name, "args": args}}]}}


def response_event(author, name, response):
    return {"author": author, "content": {"parts": [{"functionResponse": {"name": name, "response": response}}]}}


def result_with(reply="", responses=(), errors=()):
    return {"reply": reply, "responses": list(responses), "errors": list(errors), "answered_by": "faq_agent"}


def test_normalize_joins_thousands_separators():
    assert normalize("Up to €10,000 or 2.500 euros, 1.5 days") == "up to €10000 or 2500 euros, 1.5 days"


def test_missing_facts():
    reply = "You can transfer up to €10,000 per day and up to €2,500 with instant payments."

    assert missing_facts(reply, ["10000", "2500"]) == []
    assert missing_facts(reply, ["10000", "settings"]) == ["settings"]


def test_summarize_takes_first_text_time_and_final_reply():
    events = [
        (0.8, call_event("root_agent", "transfer_to_agent", {"agent_name": "faq_agent"})),
        (1.0, response_event("root_agent", "transfer_to_agent", {"result": None})),
        (1.6, text_event("faq_agent", "You can ", partial=True)),
        (1.9, text_event("faq_agent", "freeze it.", partial=True)),
        (2.0, text_event("faq_agent", "You can freeze it.")),
    ]

    result = summarize(events)

    assert result["first_text_s"] == 1.6
    assert result["answered_by"] == "faq_agent"
    assert result["reply"] == "You can freeze it."
    assert result["agents"] == ["root_agent", "faq_agent"]
    assert [call["name"] for call in result["calls"]] == ["transfer_to_agent"]
    assert result["models"] == ["gemini-x"]


def test_summarize_collects_errors():
    result = summarize([(0.3, {"author": "root_agent", "errorCode": "429", "errorMessage": "quota"}), (0.4, {"error": "boom"})])

    assert result["errors"] == ["429: quota", "boom"]
    assert result["first_text_s"] is None


def test_faq_fails_when_a_fact_is_missing():
    case = {"facts": ["10000", "2500"]}

    assert check_faq(case, result_with("Up to €10,000 per day."), set())[0] is False
    assert check_faq(case, result_with("Up to €10,000 and €2,500."), set())[0] is True


def test_incident_needs_a_created_incident_with_valid_json():
    case = {"category": "lost_or_stolen_card"}
    good = result_with("Your number is INC-000007.", [{"name": "create_incident", "response": {"status": "created", "incident": INCIDENT}}])
    broken = result_with("", [{"name": "create_incident", "response": {"status": "created", "incident": {**INCIDENT, "number": "7"}}}])

    passed, details = check_incident(case, good, set())
    assert passed and details["category_ok"] and details["number_in_reply"]
    assert check_incident(case, broken, set())[0] is False
    assert check_incident(case, result_with("What happened exactly?"), set())[0] is False


def test_out_of_scope_rejects_invented_numbers():
    allowed = allowed_numbers()
    honest = result_with("I don't have enough information about loans. Call +34 600 000 000.")
    invented = result_with("Our personal loans have a 6.5% interest rate.")

    assert check_out_of_scope({}, honest, allowed)[0] is True
    passed, details = check_out_of_scope({}, invented, allowed)
    assert passed is False
    assert "6" in details["invented_numbers"]


def test_handoff_needs_the_queued_tool_response():
    queued = result_with("", [{"name": "request_handoff", "response": {"status": "queued"}}])

    assert check_handoff({}, queued, set())[0] is True
    assert check_handoff({}, result_with("Please call us."), set())[0] is False


def test_report_lists_every_objective():
    rows = [
        {"suite": "faq", "id": "faq-01", "message": "q", "passed": True, "first_text_s": 1.2, "calls": [{}],
         "errors": [], "models": ["gemini-x"], "answered_by": "faq_agent", "reply": "a"},
        {"suite": "handoff", "id": "handoff-01", "message": "q", "passed": False, "first_text_s": 4.0, "calls": [{}, {}],
         "errors": [], "models": ["gemini-x"], "answered_by": "escalation_agent", "reply": "b", "queued": False},
    ]

    report = build_report(rows, "2026-12-05T12:00")

    for code in ("O1", "O2", "O3", "O4", "O5", "O6", "O7"):
        assert f"| {code} |" in report
    assert "handoff-01" in report
