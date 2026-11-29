from google.adk import Agent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App
from google.adk.plugins import GlobalInstructionPlugin

from kiara import config
from kiara.escalation.agent import escalation_agent
from kiara.faq.agent import faq_agent
from kiara.greeter.agent import greeter_agent

DESCRIPTION = """
Agente orquestador principal.
"""

INSTRUCTION = """
Eres el agente raíz y coordinas un equipo de subagentes.
Tu única tarea es pasar la petición del usuario al subagente más adecuado.
No puedes hablar directamente con el usuario.
"""

root_agent = Agent(
    name="root_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
    sub_agents=[greeter_agent, faq_agent, escalation_agent],
)

app = App(
    name="kiara",
    root_agent=root_agent,
    plugins=[GlobalInstructionPlugin(config.info())],
    context_cache_config=ContextCacheConfig(),
)
