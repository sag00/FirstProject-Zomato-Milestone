from __future__ import annotations

from src.config import Settings
from src.infrastructure.llm.base import LLMClient


class MockLLMClient(LLMClient):
    """Deterministic LLM client for tests and offline development."""

    def __init__(
        self,
        settings: Settings,
        response: str | None = None,
    ) -> None:
        super().__init__(settings)
        self._response = response or (
            '{"summary":"Mock summary.","recommendations":[]}'
        )
        self.calls: list[list[dict[str, str]]] = []

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        json_mode: bool = False,
    ) -> str:
        self.calls.append(messages)
        return self._response
