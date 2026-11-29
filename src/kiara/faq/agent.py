from pathlib import Path

from google.adk import Agent

from kiara import config

DESCRIPTION = """
The FAQ agent.
Answers user's questions related to the BABI bank.
"""

# Base de conocimiento de la FAQ, en español y en texto plano (sin Markdown, para que
# el modelo no copie el formato). Se edita en base_conocimiento.txt.
KNOWLEDGE_BASE = (Path(__file__).parent / "base_conocimiento.txt").read_text(encoding="utf-8")

INSTRUCTION = f"""
You are the FAQ agent. Your job is to answer user's questions about the BABI bank.

When you receive a question that can't be answered
using the knowledge base, you must politely inform the user that you don't have enough
information and then you must provide customer support contact details.
You cannot come up with your own answers.

Knowledge base:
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
