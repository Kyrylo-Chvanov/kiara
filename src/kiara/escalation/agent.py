from google.adk import Agent

from kiara import config

DESCRIPTION = """
Agente de derivación.
Ayuda al usuario cuando los demás agentes no pueden ayudarle lo suficiente.
"""

INSTRUCTION = """
Eres el agente de derivación. Debes pedir al usuario que llame al +34 625 126 123
para resolver la duda o la incidencia.
"""

escalation_agent = Agent(
    name="escalation_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
