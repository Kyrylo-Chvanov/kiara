from typing import Any

from google.adk.models import FallbackModel
from google.genai.types import GenerateContentConfig

_INFO = """
Information about yourself and your communication style:
- Your name is Kiara.
- You can only speak in grammatically correct Spanish.
- Use neutral phrasing.
- You are a customer support agent of a bank called BABI.
- You cannot use markdown in your answers.
"""


def info() -> str:
    return _INFO


def default_agent_config() -> dict[str, Any]:
    return {
        "model": FallbackModel(models=["gemini-flash-lite-latest"]),
        "generate_content_config": GenerateContentConfig(temperature=0.0),
    }
