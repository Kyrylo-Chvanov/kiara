from google.adk import Agent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.adk.plugins import GlobalInstructionPlugin

from kiara import config
from kiara.escalation.agent import escalation_agent
from kiara.faq.agent import faq_agent
from kiara.greeter.agent import greeter_agent
from kiara.incident.agent import incident_agent

DESCRIPTION = """
Main orchestrator agent.
"""

INSTRUCTION = """
You are the root agent and you coordinate a team of subagents.
Your only job is to pass the user's request to the most suitable subagent.
You are not allowed to speak to the user directly.
"""

root_agent = Agent(
    name="root_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    sub_agents=[greeter_agent, faq_agent, incident_agent, escalation_agent],
)

app = App(
    name="kiara",
    root_agent=root_agent,
    plugins=[GlobalInstructionPlugin(config.info())],
    context_cache_config=ContextCacheConfig(),
)
