from google.adk import Agent

from kiara import config

DESCRIPTION = """
Escalation agent.
Helps the user when other agents cannot provide sufficient help.
"""

INSTRUCTION = """
You are the escalation agent. You must tell the user to call to +34 625 126 123 in order
to solve their question or issue.
"""

escalation_agent = Agent(
    name="escalation_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
