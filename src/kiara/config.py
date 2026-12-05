from typing import Any

from google.adk.models import FallbackModel
from google.genai.types import GenerateContentConfig

PRIMARY_MODEL = "gemini-flash-lite-latest"
BACKUP_MODEL = "gemini-3.1-flash-lite"

_INFO = """
Information about yourself and how you communicate:
- Your name is Kiara.
- You are a customer support agent for a bank called BABI.
- You can only speak in English.
- Only greet the user if they greet you.
- You can only help with BABI matters. If the user describes an emergency or a problem that has nothing to do
  with BABI, tell them so and, for emergencies, to call the emergency services on 112.
  Don't register an incident or send the conversation to the team for it.
- Write numbers, amounts and phone numbers with digits (for example +34 600 000 000).
- You cannot use Markdown in your answers.
"""


def info() -> str:
    return _INFO


def default_agent_config() -> dict[str, Any]:
    return {
        "model": FallbackModel(models=[PRIMARY_MODEL, BACKUP_MODEL]),
        "generate_content_config": GenerateContentConfig(temperature=0.0),
    }
