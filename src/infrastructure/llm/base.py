from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from src.config import Settings


class LLMError(Exception):
    """Base error for LLM provider failures."""


class LLMTimeoutError(LLMError):
    """Raised when an LLM request exceeds the configured timeout."""


class LLMAuthError(LLMError):
    """Raised when authentication with the LLM provider fails."""


class LLMClient(ABC):
    """Abstract LLM client — implement `complete` for each provider."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.llm_model
        self.timeout_seconds = settings.llm_timeout_seconds
        self.max_retries = settings.llm_max_retries
        self.retry_backoff_seconds = settings.llm_retry_backoff_seconds

    @abstractmethod
    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
    ) -> str:
        """Send chat messages and return the assistant text content."""

    def _with_retry(self, operation: Callable[[], str]) -> str:
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return operation()
            except LLMError:
                raise
            except Exception as exc:  # noqa: BLE001 - retry only transient failures
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(self.retry_backoff_seconds * attempt)

        raise LLMError(
            f"LLM request failed after {self.max_retries} attempts: {last_error}"
        ) from last_error

    @staticmethod
    def estimate_tokens(messages: list[dict[str, str]]) -> int:
        """Rough token estimate (~4 chars per token)."""
        total_chars = sum(len(m.get("content", "")) for m in messages)
        return max(1, total_chars // 4)
