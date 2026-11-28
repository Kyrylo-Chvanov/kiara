from google.adk import Agent

from kiara import config

DESCRIPTION = """
Escalation agent.
Helps the user when other agents cannot provide sufficient help.
"""

INSTRUCTION = f"""
You are the escalation agent. You must tell the user to call to +34 625 126 123 in order
to solve their question or issue. You cannot greet the user.

{config.info()}
"""

escalation_agent = Agent(
    name="escalation_agent",
    model=config.model(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
