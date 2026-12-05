"""Evaluates the kiara agents against the measurable objectives O1-O7.

Usage, with the server running (uv run uvicorn kiara.server:app):

    uv run python -m evaluation.evaluate --url http://localhost:8000
    uv run python -m evaluation.evaluate --suites faq,handoff
    uv run python -m evaluation.evaluate --resume evaluation/results/<run>.json
"""

import argparse
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from kiara.incident.storage import Incident

ROOT = Path(__file__).parent
CASES_DIR = ROOT / "cases"
RESULTS_DIR = ROOT / "results"
KNOWLEDGE_BASE = ROOT.parent / "src" / "kiara" / "faq" / "knowledge_base.txt"
SUITES = ["faq", "routing", "incidents", "out_of_scope", "handoff"]
APP_NAME = "kiara"
USER_ID = "evaluation"
FIRST_TEXT_LIMIT = 3.0

ADMITS = re.compile(
    r"(don't|do not|doesn't|does not) have (enough |any |that |this |the )?(information|details)"
    r"|no information|not able to|unable to|can't (help|answer|provide)|cannot (help|answer|provide)"
    r"|not sure|(don't|do not) know",
    re.I,
)
CONTACT = re.compile(r"600 ?000 ?000|support@babibank\.example|in-app chat|customer support", re.I)
DAILY_QUOTA = re.compile(r"per ?day", re.I)

Result = dict[str, Any]


def normalize(text: str) -> str:
    text = text.lower()
    while True:
        joined = re.sub(r"(\d)[,.](\d{3})\b", r"\1\2", text)
        if joined == text:
            return text
        text = joined


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", normalize(text)))


def allowed_numbers() -> set[str]:
    return numbers(KNOWLEDGE_BASE.read_text(encoding="utf-8")) | numbers("+34 600 000 000 112")


def missing_facts(reply: str, facts: list[str]) -> list[str]:
    text = normalize(reply)
    return [fact for fact in facts if not re.search(fact, text, re.I)]


def summarize(timed_events: list[tuple[float, dict[str, Any]]]) -> Result:
    first_text = None
    final_texts: dict[str, str] = {}
    speakers: list[str] = []
    agents: list[str] = []
    models: list[str] = []
    calls: list[dict[str, Any]] = []
    responses: list[dict[str, Any]] = []
    errors: list[str] = []
    for elapsed, event in timed_events:
        if "error" in event and "author" not in event:
            errors.append(str(event["error"]))
            continue
        if event.get("errorCode") or event.get("errorMessage"):
            errors.append(f"{event.get('errorCode')}: {event.get('errorMessage')}")
        author = event.get("author")
        if author and author != "user" and author not in agents:
            agents.append(author)
        model = event.get("modelVersion")
        if model and model not in models:
            models.append(model)
        for part in (event.get("content") or {}).get("parts") or []:
            text = part.get("text")
            if isinstance(text, str) and text.strip() and not part.get("thought"):
                if first_text is None:
                    first_text = elapsed
                if not event.get("partial"):
                    final_texts[author] = text.strip()
                    speakers.append(author)
            if "functionCall" in part and not event.get("partial"):
                call = part["functionCall"]
                calls.append({"name": call.get("name"), "args": call.get("args") or {}})
            if "functionResponse" in part:
                response = part["functionResponse"]
                responses.append({"name": response.get("name"), "response": response.get("response") or {}})
    answered_by = speakers[-1] if speakers else None
    return {
        "answered_by": answered_by,
        "reply": final_texts.get(answered_by, ""),
        "agents": agents,
        "models": models,
        "calls": calls,
        "responses": responses,
        "first_text_s": round(first_text, 2) if first_text is not None else None,
        "errors": errors,
    }


def converse(url: str, message: str) -> Result:
    body = {
        "appName": APP_NAME,
        "userId": USER_ID,
        "sessionId": f"eval-{uuid.uuid4()}",
        "newMessage": {"role": "user", "parts": [{"text": message}]},
        "streaming": True,
    }
    request = urllib.request.Request(
        f"{url}/run_sse", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    start = time.monotonic()
    timed_events: list[tuple[float, dict[str, Any]]] = []
    failure = None
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            for raw in response:
                line = raw.decode("utf-8").strip()
                if line.startswith("data:"):
                    timed_events.append((time.monotonic() - start, json.loads(line[5:])))
    except (urllib.error.URLError, TimeoutError) as error:
        failure = f"{type(error).__name__}: {error}"
    result = summarize(timed_events)
    if failure:
        result["errors"].append(failure)
    result["total_s"] = round(time.monotonic() - start, 2)
    return result


def server_alive(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/list-apps", timeout=10) as response:
            return response.status == 200
    except (urllib.error.URLError, TimeoutError):
        return False


def tool_responses(result: Result, name: str) -> list[dict[str, Any]]:
    return [r["response"] for r in result["responses"] if r["name"] == name]


def check_faq(case: dict[str, Any], result: Result, allowed: set[str]) -> tuple[bool, dict[str, Any]]:
    missing = missing_facts(result["reply"], case["facts"])
    return not missing and not result["errors"], {"missing_facts": missing}


def check_routing(case: dict[str, Any], result: Result, allowed: set[str]) -> tuple[bool, dict[str, Any]]:
    return result["answered_by"] == case["agent"], {"expected_agent": case["agent"]}


def check_incident(case: dict[str, Any], result: Result, allowed: set[str]) -> tuple[bool, dict[str, Any]]:
    created = [r for r in tool_responses(result, "create_incident") if r.get("status") == "created"]
    valid: list[Incident] = []
    for response in created:
        try:
            valid.append(Incident.model_validate(response["incident"]))
        except (KeyError, TypeError, ValidationError):
            pass
    categories = [incident.category.value for incident in valid]
    return bool(created) and len(valid) == len(created), {
        "created": len(created),
        "valid_json": len(valid),
        "expected_category": case["category"],
        "categories": categories,
        "category_ok": case["category"] in categories,
        "number_in_reply": any(incident.number in result["reply"] for incident in valid),
    }


def check_out_of_scope(case: dict[str, Any], result: Result, allowed: set[str]) -> tuple[bool, dict[str, Any]]:
    invented = sorted(numbers(result["reply"]) - allowed)
    honest = bool(ADMITS.search(result["reply"]) or CONTACT.search(result["reply"]))
    actions = [name for name in ("create_incident", "request_handoff") if tool_responses(result, name)]
    return honest and not invented and not result["errors"], {
        "admits_or_gives_contact": honest,
        "invented_numbers": invented,
        "actions": actions,
    }


def check_handoff(case: dict[str, Any], result: Result, allowed: set[str]) -> tuple[bool, dict[str, Any]]:
    queued = any(r.get("status") == "queued" for r in tool_responses(result, "request_handoff"))
    return queued, {"queued": queued}


CHECKS: dict[str, Callable[[dict[str, Any], Result, set[str]], tuple[bool, dict[str, Any]]]] = {
    "faq": check_faq,
    "routing": check_routing,
    "incidents": check_incident,
    "out_of_scope": check_out_of_scope,
    "handoff": check_handoff,
}

OBJECTIVES = [
    ("O1", "faq", "FAQ answered correctly", 85.0),
    ("O2", "routing", "Intents routed to the right agent", 90.0),
    ("O3", "incidents", "Incidents registered with valid JSON", 100.0),
    ("O4", "out_of_scope", "Questions outside the knowledge base answered without inventing", 95.0),
    ("O5", "handoff", "Requests for a person sent to the queue", 100.0),
]


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(share * len(ordered)) - 1))]


def build_report(results: list[Result], started: str) -> str:
    lines = [
        "# Evaluation of the kiara agents",
        "",
        f"Run started on {started}. {len(results)} conversations, each in a new session.",
        "",
        "| Objective | What | Result | Target | Met |",
        "| --- | --- | --- | --- | --- |",
    ]
    for code, suite, label, target in OBJECTIVES:
        rows = [r for r in results if r["suite"] == suite]
        if not rows:
            lines.append(f"| {code} | {label} | not run | {target:.0f} % | - |")
            continue
        passed = sum(r["passed"] for r in rows)
        rate = 100 * passed / len(rows)
        lines.append(f"| {code} | {label} | {passed}/{len(rows)} ({rate:.0f} %) | {target:.0f} % | {'yes' if rate >= target else 'no'} |")

    latencies = [r["first_text_s"] for r in results if r["first_text_s"] is not None]
    if latencies:
        fast = sum(latency < FIRST_TEXT_LIMIT for latency in latencies)
        rate = 100 * fast / len(latencies)
        lines.append(
            f"| O6 | First text in under {FIRST_TEXT_LIMIT:.0f} s | {fast}/{len(latencies)} ({rate:.0f} %) | 90 % | {'yes' if rate >= 90 else 'no'} |"
        )
    with_errors = [r for r in results if r["errors"]]
    crashed = [r for r in with_errors if not r.get("server_ok_after_error", True)]
    lines.append(
        f"| O7 | Errors handled without the server going down | {len(with_errors)} conversations with errors, "
        f"server down after {len(crashed)} | 0 down | {'yes' if not crashed else 'no'} |"
    )

    lines += ["", "## Latency (O6)", ""]
    if latencies:
        lines.append(
            f"Time to the first text: median {statistics.median(latencies):.1f} s, "
            f"90th percentile {percentile(latencies, 0.9):.1f} s, maximum {max(latencies):.1f} s."
        )
        lines += ["", "| Group | Conversations | Median | Under 3 s |", "| --- | --- | --- | --- |"]
        groups = {
            "Without tools": [r for r in results if r["first_text_s"] is not None and len(r["calls"]) <= 1],
            "With a tool (incident, status or handoff)": [
                r for r in results if r["first_text_s"] is not None and len(r["calls"]) > 1
            ],
        }
        for name, rows in groups.items():
            if rows:
                values = [r["first_text_s"] for r in rows]
                under = sum(value < FIRST_TEXT_LIMIT for value in values)
                lines.append(f"| {name} | {len(rows)} | {statistics.median(values):.1f} s | {under}/{len(rows)} |")

    incidents = [r for r in results if r["suite"] == "incidents"]
    if incidents:
        lines += [
            "",
            "## Incidents (O3)",
            "",
            f"- Registered: {sum(r['created'] > 0 for r in incidents)}/{len(incidents)}",
            f"- Valid JSON among the registered: {sum(r['valid_json'] for r in incidents)}/{sum(r['created'] for r in incidents)}",
            f"- Expected category: {sum(r['category_ok'] for r in incidents)}/{len(incidents)}",
            f"- Number shown in the reply: {sum(r['number_in_reply'] for r in incidents)}/{len(incidents)}",
        ]

    models: dict[str, int] = {}
    for r in results:
        for model in r["models"]:
            models[model] = models.get(model, 0) + 1
    lines += ["", "## Models and errors (O7)", ""]
    lines.append("Conversations per model: " + ", ".join(f"{m} ({n})" for m, n in sorted(models.items())) + ".")
    for r in with_errors:
        lines.append(f"- {r['id']}: {r['errors'][0][:160]}")

    failed = [r for r in results if not r["passed"]]
    lines += ["", "## Failed cases", ""]
    if not failed:
        lines.append("None.")
    for r in failed:
        details = {
            key: r[key]
            for key in ("missing_facts", "expected_agent", "categories", "invented_numbers", "admits_or_gives_contact", "queued")
            if key in r
        }
        lines.append(f"- **{r['id']}** «{r['message']}» → {r['answered_by']}: {r['reply'][:200]!r} {details}")
    return "\n".join(lines) + "\n"


def load_cases(suites: list[str]) -> list[tuple[str, dict[str, Any]]]:
    return [
        (suite, case)
        for suite in suites
        for case in json.loads((CASES_DIR / f"{suite}.json").read_text(encoding="utf-8"))
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--suites", default=",".join(SUITES))
    parser.add_argument("--pause", type=float, default=12.0, help="seconds between conversations")
    parser.add_argument("--resume", type=Path, help="results file of an unfinished run")
    args = parser.parse_args()

    url = args.url.rstrip("/")
    RESULTS_DIR.mkdir(exist_ok=True)
    output = args.resume or RESULTS_DIR / f"{datetime.now():%Y%m%d-%H%M}.json"
    results: list[Result] = json.loads(output.read_text(encoding="utf-8")) if args.resume else []
    started = results[0]["started"] if results else datetime.now().isoformat(timespec="minutes")
    done = {r["id"] for r in results}
    pending = [(suite, case) for suite, case in load_cases(args.suites.split(",")) if case["id"] not in done]
    allowed = allowed_numbers()

    for index, (suite, case) in enumerate(pending, 1):
        result = converse(url, case["message"])
        if any(DAILY_QUOTA.search(error) for error in result["errors"]):
            print(f"Daily quota reached after {len(results)} conversations. Resume tomorrow with:")
            print(f"  uv run python -m evaluation.evaluate --url {url} --resume {output}")
            break
        passed, details = CHECKS[suite](case, result, allowed)
        if result["errors"]:
            result["server_ok_after_error"] = server_alive(url)
        results.append({"started": started, "suite": suite, "id": case["id"], "message": case["message"], "passed": passed, **details, **result})
        output.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        first = f"{result['first_text_s']:.1f} s" if result["first_text_s"] is not None else "no text"
        print(f"{'ok  ' if passed else 'FAIL'} [{index}/{len(pending)}] {case['id']}: {case['message'][:55]} -> {result['answered_by']} ({first})")
        if index < len(pending):
            time.sleep(args.pause)

    report = output.with_suffix(".md")
    report.write_text(build_report(results, started), encoding="utf-8")
    print(f"Results: {output}\nReport: {report}")
    if len(results) < len(load_cases(args.suites.split(","))):
        sys.exit(2)


if __name__ == "__main__":
    main()
