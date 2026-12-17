import os

from dotenv import load_dotenv
from openai import OpenAI

from app.core.constants import LLM_MODEL

load_dotenv()


class LLMGenerationError(RuntimeError):
    """Base exception for recoverable LLM generation failures."""


class LLMTruncatedError(LLMGenerationError):
    """Raised when the LLM stops due to token limit (finish_reason == 'length')."""


class LLMEmptyResponseError(LLMGenerationError):
    """Raised when the LLM returns no choices or empty content."""


class LLMService:

    def __init__(self):

        self.client = OpenAI(
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
            max_retries=0,
        )

    def chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        json_mode: bool = False,
        max_tokens: int = 1000,
        json_schema: dict | None = None,
        reasoning_effort: str | None = None,
    ) -> str:

        messages = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt
            }
        )
        response_kwargs = {
            "model": LLM_MODEL,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens
        }

        if reasoning_effort is not None:
            response_kwargs["reasoning_effort"] = reasoning_effort

        if json_schema is not None:
            response_kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": json_schema,
            }
        elif json_mode:
            response_kwargs["response_format"] = {"type": "json_object"}

        response = self.client.chat.completions.create(**response_kwargs)

        if not response.choices:
            raise LLMEmptyResponseError("LLM returned no response choices.")

        choice = response.choices[0]

        if choice.finish_reason == "length":
            raise LLMTruncatedError(
                "LLM response was truncated before completion."
            )

        content = choice.message.content

        if content is None or not content.strip():
            raise LLMEmptyResponseError(
                "LLM returned an empty response."
            )

        return content


llm_service = LLMService()
