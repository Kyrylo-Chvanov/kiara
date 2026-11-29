from google.adk import Agent

from kiara import config

DESCRIPTION = """
Agente de bienvenida. Saluda al usuario.
"""

INSTRUCTION = """
Eres el agente de bienvenida. Debes saludar al usuario y preguntar en qué puedes ayudar.
"""

greeter_agent = Agent(
    name="greeter_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
