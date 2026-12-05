import asyncio

import pytest
from google.adk.models import BaseLlm, FallbackModel
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import errors, types

from kiara import config


class FailingModel(BaseLlm):
    status: int

    async def generate_content_async(self, llm_request, stream=False):
        error = errors.ServerError if self.status >= 500 else errors.ClientError
        raise error(self.status, {"error": {"code": self.status, "message": "failed"}})
        yield


class AnsweringModel(BaseLlm):
    async def generate_content_async(self, llm_request, stream=False):
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=f"answer from {self.model}")]))


async def answer(model: BaseLlm) -> str:
    responses = [response async for response in model.generate_content_async(LlmRequest())]
    return responses[-1].content.parts[0].text


def test_agents_use_the_primary_model_with_a_backup():
    model = config.default_agent_config()["model"]

    assert isinstance(model, FallbackModel)
    assert model.models == [config.PRIMARY_MODEL, config.BACKUP_MODEL]


@pytest.mark.parametrize("status", [429, 503])
def test_backup_answers_when_the_primary_is_out_of_quota_or_overloaded(status):
    model = FallbackModel(models=[FailingModel(model="primary", status=status), AnsweringModel(model="backup")])

    assert asyncio.run(answer(model)) == "answer from backup"


def test_other_errors_are_not_hidden_by_the_backup():
    model = FallbackModel(models=[FailingModel(model="primary", status=400), AnsweringModel(model="backup")])

    with pytest.raises(errors.ClientError):
        asyncio.run(answer(model))
