from pathlib import Path

from google.adk import Agent

from kiara import config

DESCRIPTION = """
Agente de preguntas frecuentes.
Responde a las preguntas de los usuarios sobre el banco BABI.
"""

KNOWLEDGE_BASE = (Path(__file__).parent / "base_conocimiento.txt").read_text(encoding="utf-8")

INSTRUCTION = f"""
Eres el agente de preguntas frecuentes. Tu tarea es responder a las preguntas de los usuarios sobre el banco BABI.

Si te hacen una pregunta que no se puede responder con la base de conocimiento,
di amablemente que no tienes suficiente información y da los datos de contacto
de atención al cliente.
No puedes inventarte respuestas.

Base de conocimiento:
```
{KNOWLEDGE_BASE}
```
"""

faq_agent = Agent(
    name="faq_agent",
    **config.default_agent_config(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
