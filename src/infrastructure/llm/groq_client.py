from __future__ import annotations

import logging

from openai import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, OpenAI

from src.config import Settings
from src.infrastructure.llm.base import LLMAuthError, LLMClient, LLMError, LLMTimeoutError
from src.infrastructure.logging_config import log_llm_request

logger = logging.getLogger(__name__)


class GroqClient(LLMClient):
    """Groq chat completions client using OpenAI-compatible API."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        if not settings.llm_api_key:
            raise LLMAuthError("LLM_API_KEY is required when LLM_PROVIDER=groq")

        self._client = OpenAI(
            api_key=settings.llm_api_key,
            base_url="https://api.groq.com/openai/v1",
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
    ) -> str:
        token_estimate = self.estimate_tokens(messages)
        log_llm_request(
            logger,
            model=self.model,
            provider="groq",
            token_estimate=token_estimate,
        )

        def _call() -> str:
            kwargs: dict = {
                "model": self.model,
                "messages": messages,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            try:
                response = self._client.chat.completions.create(**kwargs)
            except AuthenticationError as exc:
                raise LLMAuthError("Invalid Groq API key") from exc
            except APITimeoutError as exc:
                raise LLMTimeoutError("Groq request timed out") from exc
            except APIConnectionError as exc:
                raise LLMError(f"Groq connection error: {exc}") from exc
            except APIStatusError as exc:
                if exc.status_code == 429:
                    raise LLMError("Groq rate limit exceeded") from exc
                raise LLMError(f"Groq API error ({exc.status_code}): {exc}") from exc

            content = response.choices[0].message.content
            if not content:
                raise LLMError("Groq returned empty response")
            return content

        return self._with_retry(_call)
