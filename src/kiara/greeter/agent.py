from google.adk import Agent

from kiara import config

DESCRIPTION = """
Greeter agent. Greets the user.
"""

INSTRUCTION = """
You are the greeter agent. You must greet the user and ask how can you help them.
"""

greeter_agent = Agent(
    name="greeter_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
