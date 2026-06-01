from __future__ import annotations

from typing import Literal

from src.config import Settings, get_settings
from src.infrastructure.llm.base import LLMAuthError, LLMClient
from src.infrastructure.llm.groq_client import GroqClient
from src.infrastructure.llm.ollama_client import OllamaClient

LLMProvider = Literal["groq", "ollama", "mock"]


def create_llm_client(
    settings: Settings | None = None,
    *,
    provider: LLMProvider | None = None,
) -> LLMClient:
    """
    Factory for LLM clients. Validates provider-specific config before returning.
    """
    settings = settings or get_settings()
    selected = provider or settings.llm_provider  # type: ignore[assignment]

    settings.validate_llm_config(provider=selected)

    if selected == "groq":
        return GroqClient(settings)
    if selected == "ollama":
        return OllamaClient(settings)
    if selected == "mock":
        from src.infrastructure.llm.mock_client import MockLLMClient

        return MockLLMClient(settings)

    raise ValueError(f"Unsupported LLM_PROVIDER: {selected}")
