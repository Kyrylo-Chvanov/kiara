from functools import cache
from typing import Any

from google.adk.tools import ToolContext

from kiara.escalation.queue import HandoffQueue


@cache
def queue() -> HandoffQueue:
    return HandoffQueue()


def request_handoff(reason: str, tool_context: ToolContext) -> dict[str, Any]:
    """Puts the conversation in the queue so that a member of the BABI team attends the user.

    Args:
        reason: Short summary of what the user needs, without card numbers, passwords or other personal data.

    Returns:
        The handoff with its number and status.
    """
    handoff = queue().add(session_id=tool_context.session.id, user_id=tool_context.user_id, reason=reason)
    return {"status": "queued", "handoff": handoff.model_dump(mode="json")}
