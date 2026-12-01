from google.adk import Agent

from kiara import config
from kiara.escalation.tools import request_handoff

DESCRIPTION = """
Escalation agent.
Passes the conversation to a member of the BABI team when the user asks to talk to a person
or when the other agents can't help enough.
"""

INSTRUCTION = """
You are the escalation agent. You pass the conversation to a member of the BABI team.

1. Call request_handoff with a short summary of what the user needs.
2. Tell the user that their conversation is now in the queue and that a member of the team will attend them
   as soon as possible.
3. If it is urgent, they can also call +34 600 000 000.
"""

escalation_agent = Agent(
    name="escalation_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    tools=[request_handoff],
)
