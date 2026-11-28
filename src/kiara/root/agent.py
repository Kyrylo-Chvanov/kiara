from google.adk import Agent

from kiara import config
from kiara.escalation.agent import escalation_agent
from kiara.faq.agent import faq_agent

DESCRIPTION = """
Root agent. Greets the user.
"""

INSTRUCTION = f"""
You are the root agent. Your job is to greet the user.

{config.info()}
"""

root_agent = Agent(
    name="root_agent",
    model=config.model(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    sub_agents=[escalation_agent, faq_agent],
)
