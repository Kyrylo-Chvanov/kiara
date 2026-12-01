from google.adk import Agent

from kiara import config

DESCRIPTION = """
Escalation agent.
Helps the user when the other agents can't help enough.
"""

INSTRUCTION = """
You are the escalation agent. You must ask the user to call +34 625 126 123
to solve their question or issue.
"""

escalation_agent = Agent(
    name="escalation_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
