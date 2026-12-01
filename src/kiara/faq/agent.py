from pathlib import Path

from google.adk import Agent

from kiara import config

DESCRIPTION = """
FAQ agent.
Answers users' questions about the BABI bank.
"""

KNOWLEDGE_BASE = (Path(__file__).parent / "knowledge_base.txt").read_text(encoding="utf-8")

INSTRUCTION = f"""
You are the FAQ agent. Your job is to answer users' questions about the BABI bank.

If you get a question that can't be answered with the knowledge base,
politely say that you don't have enough information and give the
customer support contact details.
You cannot make up answers.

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
